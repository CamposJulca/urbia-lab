"""Banco OVS aislado: dos espacios de red unidos por un puente Open vSwitch.

    h1 (netns) --veth-- br-prueba (OVS, OpenFlow 1.3) --veth-- h2 (netns)

El tráfico UDP de h1 a h2 pasa por el medidor 1. Todo es local a la máquina:
no toca interfaces físicas ni la red real. Requiere root.
"""

from __future__ import annotations

import os
import subprocess
import time
from dataclasses import dataclass, field

PUENTE = "br-prueba"
NS1, NS2 = "urbia_h1", "urbia_h2"
V1, V1P, V2, V2P = "uv1", "uv1p", "uv2", "uv2p"
IP1, IP2 = "10.99.0.1", "10.99.0.2"
OF = ["-O", "OpenFlow13"]


def _run(args: list[str], check: bool = True) -> str:
    """Ejecuta un comando sin shell y devuelve su salida estándar."""
    res = subprocess.run(args, check=check, capture_output=True, text=True)
    return res.stdout


def _existe_interfaz(nombre: str) -> bool:
    return os.path.exists(f"/sys/class/net/{nombre}")


def _esperar_que_no_existan(nombres: tuple[str, ...], limite_s: float = 5.0) -> None:
    """Espera a que el kernel termine de borrar las interfaces (se hace de forma asíncrona)."""
    fin = time.monotonic() + limite_s
    while any(_existe_interfaz(n) for n in nombres):
        if time.monotonic() > fin:
            quedan = [n for n in nombres if _existe_interfaz(n)]
            raise RuntimeError(f"No se pudieron borrar las interfaces {quedan}.")
        time.sleep(0.1)


@dataclass(frozen=True)
class Medidor:
    """Configuración de un medidor OpenFlow con banda de descarte.

    rate_kbps: tasa de la banda.
    burst_kbits: tamaño de ráfaga; None deja el valor por defecto de OVS.
    """

    rate_kbps: int
    burst_kbits: int | None = None

    def spec(self, meter_id: int = 1) -> str:
        flags = "kbps,burst" if self.burst_kbits is not None else "kbps"
        banda = f"type=drop,rate={self.rate_kbps}"
        if self.burst_kbits is not None:
            banda += f",burst_size={self.burst_kbits}"
        return f"meter={meter_id},{flags},band={banda}"


@dataclass
class Banco:
    """Monta el banco al entrar y lo desmonta al salir (también ante errores).

    Uso:
        with Banco(Medidor(20000)) as b:
            b.fijar_medidor(Medidor(5000))
            bytes_rx = b.rx_bytes()

    Con ``medidor_inicial=None`` el puente reenvía sin medidor; con ``iperf=False``
    no se arranca el flujo UDP de prueba (cada experimento genera su propia carga).
    """

    medidor_inicial: Medidor | None = None
    tasa_udp: str = "50M"
    iperf: bool = True
    puerto_medido: int | None = None  # si se da, solo el UDP a ese puerto pasa por el medidor
    _procs: list[subprocess.Popen] = field(default_factory=list, init=False)

    # -- montaje -----------------------------------------------------------
    def __enter__(self) -> Banco:
        if os.geteuid() != 0:
            raise PermissionError("El banco necesita root: ejecútalo con sudo.")
        self.desmontar()  # restos de una corrida interrumpida
        try:
            self._montar_red()
            if self.iperf:
                self._arrancar_trafico()
        except BaseException:
            self.desmontar()
            raise
        return self

    def __exit__(self, *exc) -> None:
        self.desmontar()

    def _montar_red(self) -> None:
        _run(["ovs-vsctl", "add-br", PUENTE, "--", "set", "bridge", PUENTE, "protocols=OpenFlow13"])
        for ns in (NS1, NS2):
            _run(["ip", "netns", "add", ns])
        _run(["ip", "link", "add", V1, "type", "veth", "peer", "name", V1P])
        _run(["ip", "link", "add", V2, "type", "veth", "peer", "name", V2P])
        _run(["ip", "link", "set", V1, "netns", NS1])
        _run(["ip", "link", "set", V2, "netns", NS2])
        _run(["ovs-vsctl", "add-port", PUENTE, V1P, "--", "add-port", PUENTE, V2P])
        for v in (V1P, V2P):
            _run(["ip", "link", "set", v, "up"])
        for ns, v, ip in ((NS1, V1, IP1), (NS2, V2, IP2)):
            _run(["ip", "netns", "exec", ns, "ip", "addr", "add", f"{ip}/24", "dev", v])
            _run(["ip", "netns", "exec", ns, "ip", "link", "set", v, "up"])
        p1 = _run(["ovs-vsctl", "get", "Interface", V1P, "ofport"]).strip()
        p2 = _run(["ovs-vsctl", "get", "Interface", V2P, "ofport"]).strip()
        _run(["ovs-ofctl", *OF, "del-flows", PUENTE])
        if self.medidor_inicial is not None:
            _run(["ovs-ofctl", *OF, "add-meter", PUENTE, self.medidor_inicial.spec()])
            filtro = f"in_port={p1},udp"
            if self.puerto_medido is not None:
                filtro += f",tp_dst={self.puerto_medido}"
            _run(["ovs-ofctl", *OF, "add-flow", PUENTE, f"priority=10,{filtro},actions=meter:1,output:{p2}"])
        _run(["ovs-ofctl", *OF, "add-flow", PUENTE, "priority=0,actions=NORMAL"])

    def _arrancar_trafico(self) -> None:
        dev = subprocess.DEVNULL
        self._procs.append(
            subprocess.Popen(["ip", "netns", "exec", NS2, "iperf3", "-s"], stdout=dev, stderr=dev)
        )
        time.sleep(0.5)
        # iperf3 no acepta duraciones de más de 86 400 s.
        self._procs.append(
            subprocess.Popen(
                [
                    "ip",
                    "netns",
                    "exec",
                    NS1,
                    "iperf3",
                    "-u",
                    "-c",
                    IP2,
                    "-b",
                    self.tasa_udp,
                    "-t",
                    "3600",
                    "-l",
                    "1200",
                ],
                stdout=dev,
                stderr=dev,
            )
        )
        time.sleep(2.0)
        if self.tasa_kbps(0.5) < 100:
            raise RuntimeError("No pasa tráfico por el banco: revisa iperf3 y OVS.")

    def desmontar(self) -> None:
        for p in self._procs:
            p.terminate()
        for p in self._procs:
            try:
                p.wait(timeout=2)
            except subprocess.TimeoutExpired:
                p.kill()
        self._procs.clear()
        _run(["ovs-vsctl", "--if-exists", "del-br", PUENTE], check=False)
        # Borrar el extremo de cada veth que queda en el espacio raíz elimina el par completo.
        # Si solo se borra el netns, el kernel destruye las veth de forma asíncrona y un
        # montaje inmediato puede encontrar "uv2" todavía presente.
        for v in (V1P, V2P):
            _run(["ip", "link", "del", v], check=False)
        for ns in (NS1, NS2):
            _run(["ip", "netns", "del", ns], check=False)
        _esperar_que_no_existan((V1, V1P, V2, V2P))

    # -- operación ---------------------------------------------------------
    def retardar_retorno(self, ms: float) -> None:
        """Retardo fijo en el sentido h2 -> h1 (los acuses), sin cola: emula el RTT base T0."""
        _run(["tc", "qdisc", "replace", "dev", V1P, "root", "netem", "delay", f"{ms}ms"])

    def limitar_enlace(self, tasa_kbit: int, cola_bytes: int = 200_000) -> None:
        """Convierte la salida hacia h2 en un cuello de botella con cola FIFO.

        tbf con ráfaga de un solo paquete: sirve los paquetes uno a uno a ``tasa_kbit``
        y encola hasta ``cola_bytes``. Solo afecta el sentido h1 -> h2.
        """
        _run(
            [
                "tc",
                "qdisc",
                "replace",
                "dev",
                V2P,
                "root",
                "tbf",
                "rate",
                f"{tasa_kbit}kbit",
                "burst",
                "1600",
                "limit",
                str(cola_bytes),
            ]
        )

    def fijar_medidor(self, m: Medidor) -> None:
        _run(["ovs-ofctl", *OF, "mod-meter", PUENTE, m.spec()])

    def orden_medidor(self, m: Medidor) -> subprocess.Popen:
        """Lanza mod-meter sin esperar, para medir cuándo vuelve la confirmación."""
        return subprocess.Popen(
            ["ovs-ofctl", *OF, "mod-meter", PUENTE, m.spec()],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

    def rx_bytes(self) -> int:
        out = _run(["ip", "netns", "exec", NS2, "cat", f"/sys/class/net/{V2}/statistics/rx_bytes"])
        return int(out)

    def tasa_kbps(self, segundos: float = 0.5) -> float:
        b0, t0 = self.rx_bytes(), time.perf_counter()
        time.sleep(segundos)
        return (self.rx_bytes() - b0) * 8 / 1000 / (time.perf_counter() - t0)
