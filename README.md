# SIGVET — Sistema de Gestión de Inventario, Ventas y Armado de PC

Análisis y Diseño de Sistemas · Python + NiceGUI + SQLModel + SQLite

## Cómo ejecutarlo

```bash
python -m venv .venv && source .venv/bin/activate     # en Windows: .venv\Scripts\activate
pip install -r requirements.txt
python main.py            # abre http://localhost:8080
python -m pytest -q       # pruebas (lógica, SQLite, presentación y simulación de la interfaz)
```

La base `sigvet.db` se crea sola al primer arranque, con tres usuarios de demostración, un **catálogo de ejemplo de
28 productos** (con piezas para armar PCs completas) y 4 clientes (`demo_data.py`). Si la base es de una versión
anterior, se migra sola (se agregan las columnas nuevas sin perder datos; las tablas/columnas de IMEI quedan sin uso).

| Usuario | Contraseña | Rol | Pantalla de inicio |
|---|---|---|---|
| `vendedor` | `vendedor123` | vendedor | Nueva venta |
| `encargado` | `encargado123` | encargado de inventario | Stock bajo |
| `admin` | `admin123` | administrador | Dashboard |

Variables opcionales:

| Variable | Para qué sirve | Por defecto |
|---|---|---|
| `SIGVET_DB_URL` | base de datos | `sqlite:///sigvet.db` |
| `SIGVET_SECRET` | secreto de sesión | `cambia-este-secreto` |
| `SIGVET_DEMO` | `0` = no cargar el catálogo de ejemplo | `1` |
| `SIGVET_MOSTRAR_DEMO` | `0` = ocultar los botones de cuentas de prueba del login | `1` |
| `SIGVET_TEMA` | tema inicial: `indigo`, `esmeralda`, `noche`, `carbon` | `indigo` |
| `SIGVET_IMAGENES` | carpeta de las imágenes subidas | `data/images` |
| `SIGVET_FACTURAS` | carpeta de las facturas PDF generadas | `data/facturas` |
| `SIGVET_TIENDA_NOMBRE` / `_NIT` / `_DIRECCION` / `_TELEFONO` | datos del negocio que salen en la factura | nombre genérico, resto vacío |
| `SIGVET_PORT` / `SIGVET_SHOW` | puerto / abrir navegador al arrancar | `8080` / `1` |

## Arquitectura (hexagonal / Clean Architecture)

```
domain/           entidades, objetos de valor, factory, servicio de compatibilidad, permisos y PUERTOS (interfaces)
application/      casos de uso (una clase = una responsabilidad)
infrastructure/   ADAPTADORES: repositorios SQLite (SQLModel), factura en PDF (ReportLab), hash de contraseñas
ui/               interfaz NiceGUI: sesión, menú por rol y una pantalla por caso de uso
bootstrap.py      raíz de composición: único lugar que conecta puertos con adaptadores
main.py           arranque de la aplicación
tests/            PyTest: repositorios en memoria (mocks), integración SQLite y simulación de usuario en la UI
docs/             bitácora de prompts de IA
```

Regla de dependencias: `ui → application → domain ← infrastructure`. El dominio no importa nada de afuera.

| Principio / patrón | Dónde |
|---|---|
| SRP | un caso de uso por archivo en `application/use_cases/` |
| OCP | `ProductoFactory.registrar(...)` permite nuevas categorías sin tocar casos de uso |
| DIP | los casos de uso reciben puertos (`IRepositorioProductos`, `IRepositorioVentas`, `IRepositorioUsuarios`, `IRepositorioClientes`, `IGeneradorFactura`, `IHasheadorContrasenas`) |
| Factory | `domain/factories/producto_factory.py` |
| Adapter | `infrastructure/adapters/factura_pdf.py` (ReportLab → puerto `IGeneradorFactura`) |

## Requerimientos funcionales

| RF | Descripción | Caso de uso | Pantalla | Rol |
|---|---|---|---|---|
| RF-01 | Registro de productos (con especificaciones técnicas de los componentes) | `RegistrarProducto` | Nuevo producto | encargado, admin |
| — | **Edición del catálogo**: precio, características, imagen, stock y especificaciones | `ActualizarProducto` | Catálogo → Editar producto | admin |
| RF-02 | Catálogo con filtros | `ConsultarCatalogo` | Catálogo | todos |
| RF-03 | **Armado de PC** y compatibilidad de todas las piezas | `VerificarCompatibilidad` + `domain/services/compatibilidad.py` | Armar PC | todos |
| RF-05 | Venta al contado (a nombre de un cliente registrado) | `RegistrarVentaContado` | Nueva venta | vendedor |
| RF-06 | Venta a crédito con cuotas + cotización | `RegistrarVentaCredito`, `RegistrarPagoCuota`, `Venta.cotizar_plazos` | Nueva venta, Cobranza | vendedor |
| — | **Factura en PDF** de cada venta | `ObtenerComprobante`, `GenerarFactura` | Nueva venta (al confirmar), Dashboard (historial) | vendedor, admin |
| — | Clientes (el garante solo para crédito) | `RegistrarCliente`, `ListarClientes` | Clientes | vendedor, admin |
| RF-07 | Descuento automático de stock | (dentro de las ventas) | — | sistema |
| RF-08 | Alertas de stock bajo | `ConsultarStockBajo` | Stock bajo | encargado, admin |
| RF-09 | Historial y dashboard (con mora) | `ConsultarVentas`, `ObtenerDashboard` | Dashboard | admin |
| RF-10 | Acceso por roles (RBAC) | `Autenticar`, `RegistrarUsuario`, `domain/permisos.py` | Login, Usuarios | todos |
| — | Mora en créditos | derivado de `Cuota.en_mora()` / `Venta.tiene_mora` | Cobranza, Dashboard | — |

Reglas de negocio destacadas: las cuotas se pagan en orden; el estado de un crédito se deriva de sus cuotas
(PENDIENTE → EN_PAGO → PAGADA); una venta se valida completa (cliente, stock) antes de modificar nada.

**Cambios de esta versión:** se eliminó todo lo relacionado con IMEI (verificación, reportes, búsqueda, bloqueo);
los celulares ahora son productos normales con stock. El **cliente** no es un rol que inicia sesión: es un dato
de negocio que el vendedor registra en la pestaña *Clientes* y al que se le factura.

**Interés del crédito:** 2% mensual, simple, sobre el precio original (no compuesto, no sobre saldo).
Está dentro del tope legal boliviano del artículo 409 del Código Civil (3% mensual máximo para un préstamo de
dinero). Antes de confirmar una venta a crédito, el vendedor puede cotizar varios plazos
(2, 3, 6, 12, 18 y 24 meses) sin que eso registre nada en la base de datos.

**Mora:** una cuota está en mora cuando su vencimiento ya pasó y sigue sin pagarse (se calcula por fecha). Un cliente
con una cuota en mora no puede recibir un crédito nuevo hasta regularizar.

## Ventas, clientes y factura

- **Toda venta (contado o crédito) se registra a nombre de un cliente registrado.** Cliente: nombre, CI y teléfono
  obligatorios. Garante (nombre y teléfono): opcional al registrar, **obligatorio solo para vender a crédito**.
- Cada venta guarda **una copia de los datos del cliente, del garante y de cada producto** (nombre, categoría,
  características, precio y cantidad) al momento de vender. Si después el administrador cambia un precio o un nombre,
  las ventas anteriores y sus facturas no cambian.
- Al confirmar una venta se abre la **factura** (N.° `F-000001`...) con botón **Descargar PDF** y opción de imprimir.
  El administrador puede abrir la factura de cualquier venta desde el historial del Dashboard.
- Los datos del negocio (nombre, NIT, dirección, teléfono) se configuran con variables de entorno.
- ⚠️ Es un **documento interno** del sistema: no reemplaza la factura fiscal autorizada por el SIN de Bolivia
  (eso requiere un sistema de facturación homologado y queda fuera del alcance).
- Los PDF se guardan en `data/facturas/` con un nombre firmado (HMAC) para que el enlace no se pueda adivinar.

## Armado de PC y compatibilidad

La pantalla **Armar PC** tiene un selector por pieza: procesador, placa madre, memoria RAM, almacenamiento, tarjeta de
video, fuente de poder, gabinete y enfriador (RAM y discos admiten varias piezas). Cada componente guarda sus
especificaciones técnicas (socket, tipo de memoria, formato, consumo, medidas...) al registrarse o editarse; el
formulario se dibuja a partir de `domain/value_objects/componentes.py`. El verificador separa:

- **Incompatibilidades** (la PC no funcionaría): socket procesador↔placa, tipo de memoria RAM↔placa, módulos de RAM
  vs. ranuras, discos NVMe vs. ranuras M.2, formato de placa↔gabinete, largo de la tarjeta de video↔gabinete,
  enfriador↔socket y altura↔gabinete, procesador sin gráficos integrados y sin tarjeta de video, fuente que no alcanza
  para el consumo estimado (procesador + tarjeta de video + 100 W de base), piezas únicas repetidas.
- **Advertencias**: fuente justa (menos de 25 % de margen), procesador sin disipador y sin enfriador, datos que faltan
  en la ficha de una pieza, piezas agotadas.
- **Faltantes**: piezas imprescindibles aún sin elegir. Además muestra el precio total y el consumo estimado.

No hay sugerencias automáticas de piezas: el usuario elige y el sistema verifica.

## Diseño visual

- **Menú lateral** con iconos (solo muestra lo que el rol puede usar) y barra superior con degradado.
- **4 temas** (Índigo, Esmeralda, Noche, Carbón): se cambian en vivo con el botón de paleta de la barra superior
  y se recuerdan en el navegador.
- **Login** en dos paneles, con botones que autocompletan las cuentas de demostración.
- **Catálogo** en tarjetas con foto, estado de stock, precio y características; filtros por botones, búsqueda y orden.
  Al hacer clic en una tarjeta se abre la ficha completa.
- **Nuevo producto / Editar producto**: foto de referencia (PNG/JPG/WEBP/GIF, máx. 5 MB) y características libres, ambas opcionales.
  Las fotos se guardan en `data/images/` y se sirven en `/imagenes/...`. Sin foto se muestra una **ilustración**
  automática según el tipo de producto (`ui/static/*.svg`, funcionan sin internet).
- **Nueva venta**: vista previa del producto (foto y características), cliente obligatorio y carrito con miniaturas.
- **Dashboard**: cifra principal destacada, indicadores, alertas (mora, stock bajo),
  gráfico de dona contado/crédito y barras de productos y vendedores (solo CSS, sin librerías extra).

## Seguridad (RF-10)

- Contraseñas con PBKDF2-SHA256 y sal aleatoria (nunca en texto plano).
- Mismo mensaje de error para usuario inexistente o contraseña incorrecta.
- Cada pantalla exige un permiso; si el rol no lo tiene, muestra "Acceso denegado" aunque se escriba la URL a mano.
- Las cuentas de demostración deben cambiarse antes de usar el sistema fuera de clase.

## Fuera de alcance de esta versión

Facturación fiscal (SIN), pasarela de pagos, edición y baja de clientes, ingreso de clientes al sistema con usuario propio.
