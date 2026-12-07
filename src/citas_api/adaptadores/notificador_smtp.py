"""Adaptador de notificaciones: la pasarela convierte cada correo en un SMS al destinatario."""

import smtplib
from email.message import EmailMessage

REMITENTE = "avisos@reservasalud.test"
DOMINIO_SMS = "sms.reservasalud.test"


class NotificadorSMTP:
    def __init__(self, host: str, puerto: int):
        self._host = host
        self._puerto = puerto

    def enviar(self, telefono: str, asunto: str, texto: str) -> None:
        msg = EmailMessage()
        msg["From"] = REMITENTE
        msg["To"] = f"{telefono.lstrip('+')}@{DOMINIO_SMS}"
        msg["Subject"] = asunto
        msg.set_content(texto)
        # El bloque with cierra la conexión (QUIT) aunque el envío falle.
        with smtplib.SMTP(self._host, self._puerto, timeout=10) as smtp:
            smtp.send_message(msg)
