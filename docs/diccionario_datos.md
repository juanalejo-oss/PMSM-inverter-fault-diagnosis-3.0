# Diccionario de datos — revisión v3 (Prof. Gabriel Mejía)

**Generado:** V1 PASO 4 (protocolo v3, `ops/protocolo_v3.md` §4.1, observaciones R9/D6).
**Fuentes cruzadas:** `code/dataAcq.cpp` (firmware de adquisición), `metadata/sensor_specs.csv` (ya corregido en este mismo paso), `outputs/v3/tables/v1_descriptivos_por_clase.csv` (rango observado real).

## Qué se puede confirmar directamente desde `code/dataAcq.cpp`

El firmware (Arduino) define 8 pines analógicos leídos en orden fijo y enviados por puerto serie, separados por dos espacios, en una sola línea por lectura, con `delay(100)` entre lecturas:

```
Pin 0: Pin_inline_current_Phase1   -> variable del codigo: inline_current_Phase1
Pin 1: Pin_inline_current_Phase2   -> variable del codigo: inline_current_Phase2
Pin 2: Pin_DC_Bus_Voltage          -> variable del codigo: DC_Bus_Voltage
Pin 3: Pin_DC_Bus_Current          -> variable del codigo: DC_Bus_Current
Pin 4: Pin_Temperature_HBridge1    -> variable del codigo: Temperature_HBridge1
Pin 5: Pin_Temperature_HBridge2    -> variable del codigo: Temperature_HBridge2
Pin 6: Pin_Temperature_HBridge3    -> variable del codigo: Temperature_HBridge3
Pin 7: Pin_Driver_voltage          -> variable del codigo: Driver_voltage
```

Este orden de pines coincide exactamente con el orden de columnas usado en todo el proyecto (`Ia, Ib, VDC, IDC, T1, T2, T3, VD`), verificado en V1 PASO 1 contra `raw_data/dataset_CSV.csv` (9/9 clases idénticas en orden y valores).

**Hallazgo (PASO 4):** la octava señal (`VD`) se llama en el código `Driver_voltage`, no "tensión diferencial" / "Differential voltage" como decía la versión anterior de `metadata/sensor_specs.csv`. Se corrigió ese archivo en este mismo paso (ver commit de V1).

## Tabla por variable

| Variable | Nombre en el código | Pin | Sensor declarado | Ubicación física | Rango observado (cuentas ADC, las 9 clases) | Resolución | Unidad | Polaridad | Función de transferencia / calibración |
|---|---|---|---|---|---:|---|---|---|---|
| Ia | `inline_current_Phase1` | 0 | ACS712 20A (declarado en `sensor_specs.csv`; no confirmable desde el firmware, que solo da el nombre de pin) | Corriente de fase A, en línea | 350–651 | ADC de 10 bits: 1024 niveles, códigos 0–1023 | cuentas ADC | Directa (mayor corriente → mayor cuenta, según sensibilidad declarada 100 mV/A) | No aplicada en este dataset; se mantiene en cuentas ADC (Nivel 1). `code/data_conversion_script_v4.py` tiene una fórmula de ejemplo (100 mV/A, offset 2,5 V) que **no se usa** en el pipeline canónico. |
| Ib | `inline_current_Phase2` | 1 | ACS712 20A (ídem) | Corriente de fase B, en línea | 355–647 | ídem | cuentas ADC | ídem | ídem |
| VDC | `DC_Bus_Voltage` | 2 | ACS712 20A + resistor de 100 Ω (declarado) | Bus DC, voltaje | 494–518 | ídem | cuentas ADC | Directa | No aplicada; V_ref del ADC no confirmable, no se inventa. |
| IDC | `DC_Bus_Current` | 3 | ACS712 20A (declarado) | Bus DC, corriente | 488–517 | ídem | cuentas ADC | Directa | No aplicada. |
| T1 | `Temperature_HBridge1` | 4 | NTCLE413 10k NTC + divisor 10k (declarado) | Half-bridge 1 | 281–554 | ídem | cuentas ADC | **INVERSA**: mayor temperatura → **menor** cuenta ADC (NTC) | No aplicada (sin conversión a °C en este dataset); `calibrage_thermistance.cpp`/`data_conversion_script_v4.py` tienen una ecuación de Steinhart–Hart de ejemplo, **no verificada ni usada** aquí. |
| T2 | `Temperature_HBridge2` | 5 | ídem | Half-bridge 2 | 357–542 | ídem | cuentas ADC | INVERSA | ídem |
| T3 | `Temperature_HBridge3` | 6 | ídem | Half-bridge 3 | 317–533 | ídem | cuentas ADC | INVERSA | ídem |
| VD | `Driver_voltage` | 7 | **No confirmable** desde `dataAcq.cpp` (solo da el nombre de variable y el pin; no dice qué sensor ni qué circuito) | Voltaje del driver (no "diferencial"; corregido en PASO 4) | 494–523 | ídem | cuentas ADC | No confirmable | No aplicada; varianza muy baja (1,4) ya documentada en el proyecto; circuito exacto, V_ref y cualquier calibración **no se pueden confirmar ni se inventan**. |

## Lo que NO se puede confirmar (explícito, no se rellena con supuestos)

- **V_ref del ADC** (5 V vs. 3,3 V, o un valor calibrado): no aparece en ningún archivo del repositorio. No se asume.
- **Sensibilidad real de cada ACS712** (ganancia exacta, offset de cero): `sensor_specs.csv` declara valores típicos de fábrica (100 mV/A), pero no hay evidencia de una calibración propia del banco. Se declara "declarado", no "confirmado".
- **Circuito exacto de `VD` (Driver_voltage)**: el firmware solo confirma el nombre de la variable y el pin; no hay esquemático ni comentario que describa el sensor o el divisor usado.
- **Si el ADC es de 10 bits exactamente** (0–1023): consistente con los valores observados (ningún valor fuera de ese rango en ninguna variable, ver `v1_descriptivos_por_clase.csv`), y es el rango estándar de un microcontrolador AVR tipo Arduino Uno/Nano — razonable pero no hay una línea de código que fije explícitamente la resolución del ADC (es la resolución por defecto del hardware, no configurada en `dataAcq.cpp`).

## Fecha/hora del timestamp: ¿monitor serial o reloj del dispositivo?

Revisando `code/dataAcq.cpp` completo: el firmware **no incluye ninguna llamada a una función de tiempo** (`millis()`, `micros()`, un RTC, etc.). Solo hay un `delay(100)` entre lecturas, que fija el *intervalo* aproximado pero no genera ni envía ninguna marca de tiempo. El dispositivo (Arduino) nunca envía un timestamp — las 8 lecturas se envían separadas por espacios y una línea nueva (`Serial.println`), sin ningún campo de tiempo.

**Conclusión confirmada (no es una suposición):** el prefijo `HH:MM:SS.mmm ->` que aparece en los archivos de `raw_data/fault_scenarios/` y `raw_data/normal_operation/` **no puede venir del dispositivo** (no tiene código para generarlo). Tiene que haber sido agregado por el programa que leyó el puerto serie en la computadora (un monitor serial con marca de tiempo, p. ej. el monitor serial de Arduino IDE u otro programa de terminal serie), usando el **reloj del equipo de adquisición**, no un reloj embebido en el dispositivo.

**Lo que no se puede confirmar:** cuál programa exacto generó esas marcas de tiempo (no hay metadato que lo diga), ni si hay un retardo de buffer entre la lectura real del ADC y el momento en que el monitor serial la registra. La mediana de intervalo observada (0,101 s, ~9,9 Hz) es consistente con el `delay(100)` del firmware más un pequeño overhead de transmisión/registro, lo cual es coherente con esta explicación, pero no es una confirmación independiente.

## Nota sobre `code/data_conversion_script_v4.py`

Este script (anterior a esta revisión) calcula una **potencia AC asumiendo un sistema bifásico** (`Power_AC = VD * (Ia + Ib)`, tratando dos fases como si agotaran la potencia del sistema) y otras variables derivadas (`Current_Imbalance`, medias móviles, `Temp_Diff_Max` con mediana global). **Ninguna de estas variables se usa en este trabajo**: el dataset canónico v3 (`data/processed/dataset_v3.csv`) contiene únicamente las 8 señales crudas en cuentas ADC, la etiqueta y los metadatos de procedencia/calidad temporal listados en `src/config_v3.py::METADATA_COLS`.
