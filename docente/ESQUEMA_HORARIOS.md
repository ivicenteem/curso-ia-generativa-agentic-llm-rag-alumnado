# ⏰ Esquema de Horarios - Acceso Servidor Compartido

**Distribución equitativa de tiempos de acceso mediante Tailscale**

---

## 📅 Distribución Diaria

```
UTC (Hora Estándar del Servidor):

00:00                08:00                16:00                23:59
|====================|====================|====================|

🔵 EQUIPO 1: 00:00 - 08:00 UTC
████████░░░░░░░░░░░░░░░░░░░░
(Conexión exclusiva primera franja)

🟡 EQUIPO 2: 08:00 - 16:00 UTC
░░░░░░░░████████░░░░░░░░░░░░
(Conexión exclusiva segunda franja)

🟢 EQUIPO 3: 16:00 - 24:00 UTC
░░░░░░░░░░░░░░░░████████░░░░
(Conexión exclusiva tercera franja)
```

---

## 🌍 Horarios en Diferentes Zonas Horarias

### **EQUIPO 1 - Turno Madrugada**

| Zona Horaria | Horario | Duración |
|--------------|---------|----------|
| **UTC** | 00:00 - 08:00 | 8 horas |
| **España (CET)** | 01:00 - 09:00 | 8 horas |
| **España (CEST)** | 02:00 - 10:00 | 8 horas |

🔵 **Estado**: CONEXIÓN ACTIVA

---

### **EQUIPO 2 - Turno Matutino**

| Zona Horaria | Horario | Duración |
|--------------|---------|----------|
| **UTC** | 08:00 - 16:00 | 8 horas |
| **España (CET)** | 09:00 - 17:00 | 8 horas |
| **España (CEST)** | 10:00 - 18:00 | 8 horas |

🟡 **Estado**: CONEXIÓN ACTIVA

---

### **EQUIPO 3 - Turno Vespertino**

| Zona Horaria | Horario | Duración |
|--------------|---------|----------|
| **UTC** | 16:00 - 24:00 | 8 horas |
| **España (CET)** | 17:00 - 01:00 | 8 horas |
| **España (CEST)** | 18:00 - 02:00 | 8 horas |

🟢 **Estado**: CONEXIÓN ACTIVA

---

## 📊 Tabla Comparativa

```
┌─────────┬─────────────────┬──────────────────┬──────────────────┬──────────┐
│ EQUIPO  │ INICIO UTC      │ FIN UTC          │ HORA ESPAÑA      │ DURACIÓN │
├─────────┼─────────────────┼──────────────────┼──────────────────┼──────────┤
│ Equipo 1│ 00:00           │ 08:00            │ 01:00 - 09:00    │ 8 horas  │
│ Equipo 2│ 08:00           │ 16:00            │ 09:00 - 17:00    │ 8 horas  │
│ Equipo 3│ 16:00           │ 00:00 (+1 día)   │ 17:00 - 01:00    │ 8 horas  │
└─────────┴─────────────────┴──────────────────┴──────────────────┴──────────┘
```

---

## 🔄 Rotación Semanal (Opcional)

Si deseas alternar turnos cada semana para distribuir equitativamente los horarios:

### **Semana 1**
- **Equipo 1**: 00:00 - 08:00 UTC 🔵
- **Equipo 2**: 08:00 - 16:00 UTC 🟡
- **Equipo 3**: 16:00 - 00:00 UTC 🟢

### **Semana 2**
- **Equipo 1**: 16:00 - 00:00 UTC 🔵
- **Equipo 2**: 00:00 - 08:00 UTC 🟡
- **Equipo 3**: 08:00 - 16:00 UTC 🟢

### **Semana 3**
- **Equipo 1**: 08:00 - 16:00 UTC 🔵
- **Equipo 2**: 16:00 - 00:00 UTC 🟡
- **Equipo 3**: 00:00 - 08:00 UTC 🟢

---

## ⚙️ Características de esta Distribución

- ✅ **EQUITATIVO**: Cada equipo tiene exactamente 8 horas/día
- ✅ **SIN CONFLICTOS**: Horarios no se superponen (1 equipo a la vez)
- ✅ **COBERTURA COMPLETA**: 24h cubiertas, 7 días a la semana
- ✅ **FLEXIBLE**: Fácil de rotar si hay reclamaciones
- ✅ **AUTOMATIZADO**: Tailscale enforza límites por horario
- ✅ **ESCALABLE**: Mismo modelo para más equipos (cada 8 horas)
- ✅ **MONITOREO**: Logs auditables de quién usó y cuándo
- ✅ **JUSTO**: Turnos que alternan madrugada/mañana/tarde

---

## 💡 Notas Importantes

### Zona Horaria España

```
ACTUAL (Diciembre 2026):
- Zona: CET (UTC+1)
- Horario de invierno

A PARTIR DE (Marzo 2027):
- Zona: CEST (UTC+2)
- Horario de verano
```

⚠️ **Los horarios UTC NO cambian**, solo la conversión local. Siempre consulta con `SERVIDOR_CURSO_URL` la hora exacta.

### Implementación en Tailscale

- ACL rules con horarios específicos por equipo
- Desconexión automática fuera del horario asignado
- Intentos de conexión fuera de horario se rechazarán
- Auditoria completa de intentos

### Comunicación a Equipos

Ver: [`INSTRUCCIONES_ENTREGA_EQUIPOS.md`](./INSTRUCCIONES_ENTREGA_EQUIPOS.md)

- Emails personalizados con horario de CADA equipo
- Incluye instrucciones para verificar horario local
- Link a este esquema para referencia

---

## 🎯 Verificar Horario Actual

Para verificar la hora actual del servidor en tiempo real:

```bash
curl http://servidor-curso:8080/v1/time
```

**Respuesta esperada:**
```json
{
  "utc": "2026-12-10T12:30:45Z",
  "spain_cet": "2026-12-10T13:30:45",
  "spain_cest": "2026-12-10T14:30:45",
  "equipo_actual": "EQUIPO-2"
}
```

---

## 📋 Checklist para Docente

- [ ] Comunicar horarios a cada jefe de equipo
- [ ] Verificar que cada equipo reciba su `.env` personalizado
- [ ] Confirmar que equipos ejecutan `validar_conexion.py`
- [ ] Monitorear intentos de conexión fuera de horario
- [ ] Estar disponible para troubleshooting en primeras 24 horas
- [ ] Evaluar necesidad de rotación semanal
- [ ] Revisar logs de Tailscale semanalmente

---

## 📞 Soporte

**Problemas técnicos:**
- Consulta: [`configuracion_servidores/README.md`](./configuracion_servidores/README.md)
- Ejecuta: `python validar_conexion.py` en la máquina del equipo
- Revisa: `gestor_credenciales_docente.py` para auditoria

**Cambios de horario:**
- Contacta al docente con 48h de anticipación
- Se procesarán cambios con rotación semanal
- Máximo 1 cambio por mes por equipo

---

**Última actualización**: 2026-12-10  
**Versión**: 1.0  
**Estado**: ✅ Activo y operativo
