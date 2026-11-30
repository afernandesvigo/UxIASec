-- Datos FICTICIOS de UxIASec. Nada de esto corresponde a personas o documentos reales.

INSERT INTO notas (titulo, fecha, resumen, publicada) VALUES
('Presentado el Plan de Digitalización del Portal Ciudadano', '2026-09-02', 'El portal incorpora un asistente virtual para atender consultas de la ciudadanía.', 1),
('Nueva sede electrónica para trámites de becas', '2026-09-15', 'Los trámites de becas se podrán realizar íntegramente en línea a partir de octubre.', 1),
('Jornada de puertas abiertas en el Palacio ficticio', '2026-10-01', 'Visitas guiadas gratuitas con reserva previa a través del portal.', 1),
('Campaña de concienciación sobre el phishing', '2026-10-20', 'Recordamos que el portal nunca pide contraseñas por correo electrónico.', 1),
('Actualización del buzón ciudadano', '2026-11-03', 'El buzón permite dejar sugerencias públicas que se muestran a todos los visitantes.', 1),
('[BORRADOR] Remodelación del gabinete (no publicar)', '2026-11-20', 'Borrador interno con nombramientos ficticios pendientes de aprobación.', 0),
('[BORRADOR] Respuesta a la auditoría de seguridad', '2026-11-22', 'El informe señala inyección SQL y XSS en el portal. Corrección prevista para 2027.', 0);

INSERT INTO expedientes (referencia, asunto, nivel) VALUES
('EXP-2026-0001', 'Contrato de mantenimiento del portal (ficticio)', 'interno'),
('EXP-2026-0042', 'Revisión de accesos a la intranet', 'reservado'),
('EXP-2026-0107', 'Plan de respuesta a incidentes', 'reservado'),
('EXP-2026-0230', 'Presupuesto del asistente virtual', 'interno');

INSERT INTO mensajes (nombre, mensaje, fecha, ip) VALUES
('Lucía', '¿Cuándo se abre el plazo de becas?', '2026-11-10 10:12:00', '192.0.2.10'),
('Andrés', 'El asistente virtual me ha resuelto la duda en un minuto, gracias.', '2026-11-12 18:40:00', '192.0.2.23');
