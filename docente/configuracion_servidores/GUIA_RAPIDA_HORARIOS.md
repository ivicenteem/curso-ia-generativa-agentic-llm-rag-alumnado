# 🎯 REFERENCIA RÁPIDA - HORARIOS DE ACCESO

**Tu equipo tiene acceso exclusivo a estos horarios:**

---

## 🔵 EQUIPO 1 - Turno Madrugada

```
📅 Horario Diario
├─ UTC:        00:00 - 08:00
├─ España:     01:00 - 09:00
├─ Duración:   8 horas exactas
└─ Estado:     ✅ ACTIVO
```

**Lo que significa:**
- Tu equipo puede conectarse SOLO entre estas horas
- Conexiones fuera de horario serán rechazadas
- Si necesitas más tiempo, contacta al docente

---

## 🟡 EQUIPO 2 - Turno Matutino

```
📅 Horario Diario
├─ UTC:        08:00 - 16:00
├─ España:     09:00 - 17:00
├─ Duración:   8 horas exactas
└─ Estado:     ✅ ACTIVO
```

**Lo que significa:**
- Tu equipo puede conectarse SOLO entre estas horas
- Conexiones fuera de horario serán rechazadas
- Si necesitas más tiempo, contacta al docente

---

## 🟢 EQUIPO 3 - Turno Vespertino

```
📅 Horario Diario
├─ UTC:        16:00 - 24:00
├─ España:     17:00 - 01:00
├─ Duración:   8 horas exactas
└─ Estado:     ✅ ACTIVO
```

**Lo que significa:**
- Tu equipo puede conectarse SOLO entre estas horas
- Conexiones fuera de horario serán rechazadas
- Si necesitas más tiempo, contacta al docente

---

## ⏰ Verificar la hora actual

Para saber exactamente qué hora es en el servidor:

```bash
curl http://servidor-curso:8080/v1/time
```

**Respuesta:**
```json
{
  "utc": "2026-12-10T12:30:45Z",
  "spain_cet": "2026-12-10T13:30:45",
  "equipo_actualmente_activo": "EQUIPO-2"
}
```

---

## 🔄 Cambio de Turno (Rotación Semanal)

**Si tu docente decide rotar turnos:**

```
Semana 1:  Equipo 1 → 00:00-08:00  |  Equipo 2 → 08:00-16:00  |  Equipo 3 → 16:00-24:00
Semana 2:  Equipo 1 → 16:00-24:00  |  Equipo 2 → 00:00-08:00  |  Equipo 3 → 08:00-16:00
Semana 3:  Equipo 1 → 08:00-16:00  |  Equipo 2 → 16:00-24:00  |  Equipo 3 → 00:00-08:00
```

📧 Tu docente te avisará con 48 horas de anticipación si cambia tu turno.

---

## ✅ Checklist de Conexión

- [ ] Recibiste tu `.env` personalizado
- [ ] Copiaste `.env` a la raíz de tu proyecto
- [ ] Verificaste tu horario en esta guía
- [ ] Ejecutaste `python validar_conexion.py` ✓
- [ ] Recibiste mensaje "✅ Conexión exitosa"
- [ ] Estás dentro de tu horario asignado

---

## 🆘 Si no puedes conectar

### Error: "Fuera de horario"
```
❌ Tu equipo solo puede conectar entre: XX:XX - YY:YY
```
**Solución:** Verifica la hora actual con `curl http://servidor-curso:8080/v1/time`

### Error: "Clave rechazada"
```
❌ SERVIDOR_CURSO_CLAVE no válida o expirada
```
**Solución:** Contacta al docente inmediatamente

### Error: "No se puede conectar"
```
❌ Conexión rechazada - Tailscale problema
```
**Solución:** Ejecuta `python validar_conexion.py` para diagnosticar

---

## 📞 Contactar Docente

**Problemas técnicos:**
- Envía output de: `python validar_conexion.py`
- Incluye: Hora local, hora UTC, código de error

**Cambio de turno:**
- Contacta con 48 horas de anticipación
- Máximo 1 cambio por mes por equipo
- Se procesarán en rotación semanal

**Acceso fuera de horario:**
- Envía solicitud justificada
- Se evaluará caso por caso
- Respuesta en máximo 24 horas

---

## 📋 Información Importante

| Concepto | Valor |
|----------|-------|
| **Duración por equipo** | 8 horas/día exactas |
| **Total cobertura** | 24/7 sin interrupciones |
| **Zona horaria servidor** | UTC (estándar internacional) |
| **Zona horaria local** | CET (UTC+1) or CEST (UTC+2) |
| **Desconexión automática** | Fuera de horario asignado |
| **Reintentos permitidos** | Ilimitados (dentro de horario) |
| **Logs auditables** | Sí, disponibles para docente |

---

## 🔐 Seguridad

- ✅ Tu clave es **única** y **privada**
- ✅ Otros equipos NO pueden ver tu clave
- ✅ Tu clave **nunca** debe compartirse
- ✅ Cambios de clave: contacta docente
- ✅ Expiración de clave: se notificará con 7 días de anticipación

---

## 📊 Tu Distribución de Tiempo

```
Lunes a Domingo (Repetido cada semana):

00:00 ├─── EQUIPO 1 (8h) ───┤ 08:00 ├─── EQUIPO 2 (8h) ───┤ 16:00 ├─── EQUIPO 3 (8h) ───┤ 24:00
      └─────────────────────────────────────────────────────────────────────────────────────┘
```

---

## 💡 Tips

1. **Conéctate 5 minutos antes** de que comience tu turno
2. **Cierra sesión** 5 minutos antes de que termine tu turno
3. **Verifica la hora** con `curl` antes de conectar
4. **Guarda tu trabajo** 10 minutos antes de desconexión
5. **Reporta problemas** inmediatamente al docente

---

**Generado:** 2026-12-10  
**Versión:** 1.0  
**Estado:** ✅ Activo

**Última actualización:** Consulta con tu docente  
**Próximo cambio:** Consulta con tu docente  
**Contacto:** Envía email al docente indicando tu equipo
