"""Pruebas unitarias de los casos de uso: sin base de datos, sin red, sin reloj real."""

from datetime import datetime, timedelta

import pytest

from citas_api.aplicacion.citas import CancelarCita, ConsultarHistorial, ReservarCita
from citas_api.dominio.errores import (
    CitaNoEncontrada,
    DatosNoValidos,
    OperacionNoPermitida,
    SinDisponibilidad,
)
from tests.unit.dobles import NotificadorEspia, RelojFijo, RepositorioEnMemoria

AHORA = datetime(2026, 11, 23, 9, 0)  # lunes
LUNES_10 = "2026-11-30T10:00:00"
INICIO_LUNES_10 = datetime(2026, 11, 30, 10, 0)


@pytest.fixture
def repo():
    return RepositorioEnMemoria()


@pytest.fixture
def espia():
    return NotificadorEspia()


@pytest.fixture
def reservar(repo, espia):
    return ReservarCita(repo, espia, RelojFijo(AHORA))


def cancelar_a_las(repo, espia, momento: datetime) -> CancelarCita:
    """CancelarCita con el reloj parado en el instante que se elija."""
    return CancelarCita(repo, espia, RelojFijo(momento))


# --- Reservar ------------------------------------------------------------------------------
def test_reserva_asigna_primer_profesional_libre_y_notifica(reservar, espia):
    cita = reservar("Paciente Uno", "600 111 222", "dermatologia", LUNES_10)
    assert (cita.id, cita.profesional.nombre) == (1, "Dr. Pablo Santos")
    assert cita.fin == datetime(2026, 11, 30, 10, 30)
    assert espia.enviados == [
        (
            "600111222",
            "Cita confirmada",
            "ReservaSalud: cita de dermatologia el 30/11/2026 a las 10:00"
            " con Dr. Pablo Santos. Ref. 1",
        )
    ]


def test_segunda_reserva_a_la_misma_hora_va_al_siguiente(reservar):
    reservar("A", "600111222", "dermatologia", LUNES_10)
    assert reservar("B", "600111333", "dermatologia", LUNES_10).profesional.id == 5


def test_sin_profesionales_libres_lanza_sin_disponibilidad_y_no_envia_sms(reservar, espia):
    reservar("A", "600111222", "dermatologia", LUNES_10)
    reservar("B", "600111333", "dermatologia", LUNES_10)
    enviados_antes = list(espia.enviados)
    with pytest.raises(SinDisponibilidad, match="No hay profesionales libres"):
        reservar("C", "600111444", "dermatologia", LUNES_10)
    assert espia.enviados == enviados_antes


def test_datos_no_validos_no_guardan_ni_notifican(reservar, repo, espia):
    with pytest.raises(DatosNoValidos, match="Especialidad desconocida"):
        reservar("A", "600111222", "traumatologia", LUNES_10)
    assert repo.historial("600111222") == []
    assert espia.enviados == []


# --- Cancelar ------------------------------------------------------------------------------
def test_cancelar_cita_inexistente_lanza_cita_no_encontrada(repo, espia):
    with pytest.raises(CitaNoEncontrada, match="La cita no existe"):
        cancelar_a_las(repo, espia, AHORA)(99)
    assert espia.enviados == []


def test_cancelar_cita_pasada_se_rechaza(reservar, repo, espia):
    cita = reservar("A", "600111222", "dermatologia", LUNES_10)
    despues = INICIO_LUNES_10 + timedelta(days=1)
    with pytest.raises(OperacionNoPermitida, match="La cita ya ha pasado"):
        cancelar_a_las(repo, espia, despues)(cita.id)
    assert repo.obtener(cita.id).estado == "activa"


def test_cancelar_dos_veces_se_rechaza(reservar, repo, espia):
    cita = reservar("A", "600111222", "dermatologia", LUNES_10)
    cancelar_a_las(repo, espia, AHORA)(cita.id)
    with pytest.raises(OperacionNoPermitida, match="La cita ya estaba cancelada"):
        cancelar_a_las(repo, espia, AHORA)(cita.id)


# Regla de las 24 horas con valores límite. La regla rechaza si `inicio - ahora < 24 h`,
# así que exactamente 24 h de antelación SÍ se permite (no es menor que 24 h).
@pytest.mark.parametrize(
    ("antelacion", "se_permite"),
    [
        (timedelta(hours=24, minutes=1), True),
        (timedelta(hours=24), True),
        (timedelta(hours=23, minutes=59), False),
    ],
    ids=["24h01m", "24h00m", "23h59m"],
)
def test_regla_de_las_24_horas(reservar, repo, espia, antelacion, se_permite):
    cita = reservar("A", "600111222", "dermatologia", LUNES_10)
    cancelar = cancelar_a_las(repo, espia, INICIO_LUNES_10 - antelacion)
    if se_permite:
        cancelar(cita.id)
        assert repo.obtener(cita.id).estado == "cancelada"
        assert espia.enviados[-1] == (
            "600111222",
            "Cita cancelada",
            "ReservaSalud: se ha cancelado su cita de dermatologia del 30/11/2026"
            " a las 10:00. Ref. 1",
        )
    else:
        with pytest.raises(OperacionNoPermitida, match="24 horas de antelación"):
            cancelar(cita.id)
        assert repo.obtener(cita.id).estado == "activa"
        assert len(espia.enviados) == 1  # solo el SMS de la reserva


def test_una_cita_cancelada_libera_la_franja(reservar, repo, espia):
    cita = reservar("A", "600111222", "dermatologia", LUNES_10)
    cancelar_a_las(repo, espia, AHORA)(cita.id)
    assert reservar("B", "600111333", "dermatologia", LUNES_10).profesional.id == 4


# --- Historial -----------------------------------------------------------------------------
def test_historial_quita_los_espacios_del_telefono(reservar, repo):
    reservar("A", "600 111 222", "dermatologia", LUNES_10)
    citas = ConsultarHistorial(repo)("600 111 222")
    assert [c.id for c in citas] == [1]
