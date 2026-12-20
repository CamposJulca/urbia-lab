
#include <stdio.h>
#include <stdlib.h>
#include <math.h>
#include <string.h>
#include <unistd.h>
/* Lazo cerrado de fluido: retardo de cola d (s) con retraso de primer orden tau hacia dstat(rho);
   rho = rho_bg + r. Sensor: muestrea d cada TS; la muestra llega tras d(t_k)+T0/2 (FIFO, orden preservado).
   Actuador: el comando se aplica Da segundos despues. Reg 0 = tasa (r), Reg 1 = ventana (r = W/(T0+d)). */
#ifndef DT
#define DT 0.001 /* paso de Euler (s); compilar con -DDT=0.0005 para comprobar convergencia */
#endif
static double S_=0.0016, T0=0.05, TS=0.1, B=0.2, REQ=0.2;
static double dstat(double rho){ double rc = rho<0.99?rho:0.99; return S_*rc/(1-rc); }
/* devuelve 1 si converge; *tset = tiempo de asentamiento (banda 5%) */
int sim(int reg,double rho0,double tau,double Da,double k,double h,double Tend,double *tset){
  double dref=dstat(rho0), rbg=rho0-REQ, Weq=REQ*(T0+dref);
  long N=(long)(Tend/DT), ns=(long)(TS/DT);
  int nsamp=(int)(Tend/TS)+5; double *sv=malloc(sizeof(double)*nsamp), *sa=malloc(sizeof(double)*nsamp);
  int nq=nsamp*2+10; double *cv=malloc(sizeof(double)*nq), *ca=malloc(sizeof(double)*nq); int ch=0,ct=0;
  double d=dref, x = reg==0? REQ*(1+h) : Weq*(1+h); /* estado del regulador */
  double u = x; /* valor aplicado en el actuador */
  int ksamp=0, kused=-1; double lastarr=0; double tlast_out=0; int out=1; double maxdev_tail=0, p1=0, p2=0;
  for(long i=0;i<N;i++){ double t=i*DT;
    /* actuador: aplicar comandos vencidos */
    while(ch<ct && ca[ch]<=t){ u=cv[ch]; ch++; }
    double r = reg==0? u : u/(T0+d);
    if(r>1.0) r=1.0;
    if(r<0.001) r=0.001;
    double rho=rbg+r;
    double dd=(dstat(rho)-d)/tau + (rho>1? rho-1:0);
    d+=DT*dd;
    if(d>B) d=B;
    if(d<0) d=0;
    /* sensor */
    if(i%ns==0){ double a=t+d+T0/2; if(a<lastarr)a=lastarr; lastarr=a; sv[ksamp]=d; sa[ksamp]=a; ksamp++; }
    /* regulador: procesa muestras llegadas */
    while(kused+1<ksamp && sa[kused+1]<=t){ kused++; double e=sv[kused]/dref-1;
      double scale = reg==0? REQ:Weq; x += -k*TS*e*scale;
      double lo = reg==0? 0.001: 0.001*(T0+dref), hi = reg==0? 1.0: 1.0*(T0+B);
      if(x<lo) x=lo; /* antiwindup por recorte */
      if(x>hi) x=hi;
      if(ct<nq){ cv[ct]=x; ca[ct]=t+Da; ct++; } }
    double dev=fabs(d/dref-1);
    if(dev>0.05){ tlast_out=t; }
    if(t>Tend-20 && dev>maxdev_tail) maxdev_tail=dev;
    if(i>N/4 && i<N/2 && dev>p1) p1=dev;
    if(i>3*N/4 && dev>p2) p2=dev;
    if(!isfinite(d)) {out=0;break;}
  }
  free(sv);free(sa);free(cv);free(ca);
  *tset=tlast_out;
  return out && maxdev_tail<0.02 && (p2<p1 || p2<1e-6);
}
double kcrit(int reg,double rho0,double tau,double Da,double Tend){
  double lo=0.001,hi=0.001,ts; while(hi<500 && sim(reg,rho0,tau,Da,hi,0.01,Tend,&ts)) {lo=hi; hi*=2;}
  if(hi>=500) return 500;
  for(int b=0;b<14;b++){ double m=sqrt(lo*hi); if(sim(reg,rho0,tau,Da,m,0.01,Tend,&ts)) lo=m; else hi=m; }
  return lo; }
double hmax(int reg,double rho0,double tau,double Da,double k,double Tend){
  double ts; if(!sim(reg,rho0,tau,Da,k,0.01,Tend,&ts)) return 0;
  double lo=0.01,hi=4.0; if(sim(reg,rho0,tau,Da,k,hi,Tend,&ts)) return hi;
  for(int b=0;b<12;b++){ double m=(lo+hi)/2; if(sim(reg,rho0,tau,Da,k,m,Tend,&ts)) lo=m; else hi=m; }
  return lo; }
static void uso(const char *p){
  fprintf(stderr,
    "Uso: %s [-s S] [-b B] [-t tau1,tau2,...] [-a nombre=Da ...]\n"
    "  -s S   escala de la cola en s (d_s = S*rho/(1-rho)); banco 0.0016, enlace lento 0.16\n"
    "  -b B   buffer en s; banco 0.2, enlace lento 20\n"
    "  -t     constantes de tiempo de la planta en s (por defecto 0.1,0.2,0.3)\n"
    "  -a     actuador con su retardo en s, p. ej. -a OVS_medido=0.129 (se repite)\n"
    "Sin -a usa los seis escenarios de Kuzniar 2018 del informe.\n"
    "Salida: CSV por stdout.\n", p);
}

int main(int argc,char**argv){
  const char *an[16]; double ad[16]; int na=0; int opt;
  double taus[8]={0.1,0.2,0.3}; int nt=3;
  static char buf[16][64];
  while((opt=getopt(argc,argv,"s:b:t:a:h"))!=-1){
    switch(opt){
      case 's': S_=atof(optarg); break;
      case 'b': B=atof(optarg); break;
      case 't': { nt=0; char *s=optarg;
        while(*s && nt<8){ taus[nt++]=strtod(s,&s); if(*s==',') s++; else break; }
        if(nt==0){ uso(argv[0]); return 2; } break; }
      case 'a': { if(na>=15){ fprintf(stderr,"maximo 15 actuadores\n"); return 2; }
        char *eq=strchr(optarg,'='); if(!eq){ uso(argv[0]); return 2; }
        size_t n=(size_t)(eq-optarg); if(n>=sizeof buf[0]) n=sizeof buf[0]-1;
        memcpy(buf[na],optarg,n); buf[na][n]=0; an[na]=buf[na]; ad[na]=atof(eq+1); na++; break; }
      default: uso(argv[0]); return opt=='h'?0:2;
    }
  }
  if(na==0){
    const char *dn[]={"A_medidor","B_barrier_100ms","B_barrier_250ms","B_barrier_400ms","C_reglas_normal","C_reglas_saturada"};
    double dd[]={0.001,0.1,0.25,0.4,0.294,12.5};
    for(na=0;na<6;na++){ an[na]=dn[na]; ad[na]=dd[na]; }
  }
  /* El primer actuador da la ganancia de referencia k_crit_A (columna h_max_kA). */
  double rhos[]={0.5,0.6,0.7,0.75,0.8,0.85,0.875,0.9,0.925,0.95};
  printf("regulador,rho,tau,actuador,Da_s,k_crit_A,k_crit_act,h_max_kA,h_max_propia,t_asent_h50_propia_s,converge_h50_propia\n");
  for(int reg=0;reg<2;reg++) for(int ir=0;ir<10;ir++) for(int it=0;it<nt;it++){
    double rho=rhos[ir],tau=taus[it]; double kA=kcrit(reg,rho,tau,ad[0],200);
    for(int ia=0;ia<na;ia++){ double Tend = (ad[ia]>5? 900:200) * (S_>0.01? 3:1);
      double kc = ia==0? kA : kcrit(reg,rho,tau,ad[ia],Tend);
      double hA=hmax(reg,rho,tau,ad[ia],0.5*kA,Tend);
      double hp=hmax(reg,rho,tau,ad[ia],0.5*kc,Tend); double ts; int c=sim(reg,rho,tau,ad[ia],0.5*kc,0.5,Tend,&ts);
      printf("%s,%.3f,%.3g,%s,%.3f,%.4g,%.4g,%.3f,%.3f,%.2f,%d\n", reg==0?"tasa":"ventana",rho,tau,an[ia],ad[ia],kA,kc,hA,hp,c?ts:-1,c);
      fflush(stdout);} }
  return 0;
}
