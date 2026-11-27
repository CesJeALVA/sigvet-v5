"""Catálogo de demostración: se carga solo si la base está vacía (ver main.py).
Sirve para mostrar el sistema en la sustentación sin tener que registrar productos a mano.

Los componentes traen sus especificaciones (socket, memoria, consumo, medidas...) para poder probar el
armado de una PC completa, con combinaciones compatibles e incompatibles."""
from bootstrap import Servicios

# (categoría, nombre, precio, stock, stock_mínimo, atributos). Las características van en
# atributos["caracteristicas"] (lista) y se guardan como texto, una por línea.
CATALOGO_DEMO = [
    # ---- Laptops
    ("laptop", "Laptop Lenovo IdeaPad 15", 4200, 6, 2, {"caracteristicas": [
        "Intel Core i5 · 12.ª generación", "8 GB RAM DDR4 · SSD 512 GB", "Pantalla 15.6\" Full HD", "Windows 11 Home"]}),
    ("laptop", "Laptop HP Pavilion 14", 5100, 4, 2, {"caracteristicas": [
        "AMD Ryzen 5 5500U", "16 GB RAM · SSD 512 GB", "Pantalla 14\" IPS", "Batería de hasta 9 horas"]}),
    ("laptop", "Laptop Gamer ASUS TUF F15", 8900, 2, 2, {"caracteristicas": [
        "Intel Core i7 · RTX 3050", "16 GB RAM · SSD 1 TB", "Pantalla 144 Hz", "Teclado retroiluminado"]}),
    # ---- Celulares
    ("celular", "Samsung Galaxy A15", 1800, 5, 2, {"caracteristicas": [
        "Pantalla Super AMOLED 6.5\"", "128 GB · 4 GB RAM", "Cámara 50 MP", "Batería 5000 mAh"]}),
    ("celular", "Xiaomi Redmi Note 13", 1650, 4, 2, {"caracteristicas": [
        "Pantalla AMOLED 120 Hz", "256 GB · 8 GB RAM", "Cámara 108 MP", "Carga rápida 33 W"]}),
    ("celular", "iPhone 12 (seminuevo)", 3200, 2, 1, {"caracteristicas": [
        "Pantalla Super Retina 6.1\"", "64 GB", "Doble cámara 12 MP", "Batería al 88 %"]}),
    # ---- Accesorios
    ("accesorio", "Mouse inalámbrico Logitech M170", 80, 25, 5, {"caracteristicas": [
        "Conexión inalámbrica 2.4 GHz", "Alcance de 10 m", "Pila incluida"]}),
    ("accesorio", "Teclado mecánico Redragon Kumara", 320, 12, 4, {"caracteristicas": [
        "Switches mecánicos azules", "Retroiluminación LED", "Formato TKL compacto"]}),
    ("accesorio", "Auriculares gamer HyperX Cloud", 450, 3, 5, {"caracteristicas": [
        "Sonido envolvente 7.1", "Micrófono desmontable", "Almohadillas de espuma viscoelástica"]}),
    ("accesorio", "Cable HDMI 2 m", 25, 40, 10, {"caracteristicas": [
        "HDMI 2.0 · 4K a 60 Hz", "Conectores dorados"]}),
    ("accesorio", "Cargador USB-C 25 W", 90, 18, 6, {"caracteristicas": [
        "Carga rápida 25 W", "Compatible con Android y iPhone", "Protección contra sobrecalentamiento"]}),

    # ---- Componentes para armar una PC ------------------------------------------------------------
    # Procesadores
    ("componente", "Procesador AMD Ryzen 5 5600", 1250, 8, 3, {
        "tipo": "procesador", "socket": "AM4", "consumo_w": 65, "graficos_integrados": False, "incluye_cooler": True,
        "caracteristicas": ["6 núcleos · 12 hilos", "Hasta 4.4 GHz", "Incluye disipador Wraith Stealth"]}),
    ("componente", "Procesador Intel Core i5-12400", 1450, 6, 2, {
        "tipo": "procesador", "socket": "LGA1700", "consumo_w": 65, "graficos_integrados": True, "incluye_cooler": True,
        "caracteristicas": ["6 núcleos · 12 hilos", "Gráficos integrados UHD 730"]}),
    ("componente", "Procesador AMD Ryzen 7 7700X", 2300, 3, 2, {
        "tipo": "procesador", "socket": "AM5", "consumo_w": 105, "graficos_integrados": True, "incluye_cooler": False,
        "caracteristicas": ["8 núcleos · 16 hilos", "Hasta 5.4 GHz", "No incluye disipador"]}),
    # Placas madre
    ("componente", "Placa madre MSI B450M Pro", 780, 5, 2, {
        "tipo": "placa_madre", "socket": "AM4", "tipo_memoria": "DDR4", "factor": "Micro-ATX",
        "ranuras_ram": 4, "ranuras_m2": 1, "caracteristicas": ["Hasta 64 GB de RAM", "Ranura M.2 NVMe"]}),
    ("componente", "Placa madre ASUS Prime B660M", 980, 4, 2, {
        "tipo": "placa_madre", "socket": "LGA1700", "tipo_memoria": "DDR4", "factor": "Micro-ATX",
        "ranuras_ram": 4, "ranuras_m2": 2, "caracteristicas": ["Ranuras M.2 NVMe x2", "HDMI y DisplayPort"]}),
    ("componente", "Placa madre Gigabyte B650 Aorus", 1350, 3, 2, {
        "tipo": "placa_madre", "socket": "AM5", "tipo_memoria": "DDR5", "factor": "ATX",
        "ranuras_ram": 4, "ranuras_m2": 3, "caracteristicas": ["Formato ATX", "PCIe 5.0"]}),
    # Memoria RAM
    ("componente", "Memoria RAM Kingston Fury 16 GB", 420, 10, 4, {
        "tipo": "ram", "tipo_memoria": "DDR4", "modulos": 2, "caracteristicas": ["Kit 2 x 8 GB", "3200 MHz", "Disipador incluido"]}),
    ("componente", "Memoria RAM Corsair Vengeance 32 GB", 760, 7, 3, {
        "tipo": "ram", "tipo_memoria": "DDR5", "modulos": 2, "caracteristicas": ["Kit 2 x 16 GB", "5600 MHz", "Perfil XMP 3.0"]}),
    # Almacenamiento
    ("componente", "SSD NVMe Kingston NV2 500 GB", 290, 12, 4, {
        "tipo": "almacenamiento", "interfaz": "NVMe (M.2)", "caracteristicas": ["500 GB", "Lectura hasta 3500 MB/s"]}),
    ("componente", "SSD SATA Crucial BX500 480 GB", 230, 15, 5, {
        "tipo": "almacenamiento", "interfaz": "SATA", "caracteristicas": ["480 GB", "Lectura hasta 540 MB/s"]}),
    # Tarjetas de video
    ("componente", "Tarjeta de video RTX 3060 12 GB", 2900, 4, 2, {
        "tipo": "tarjeta_video", "consumo_w": 170, "longitud_mm": 242, "caracteristicas": ["12 GB GDDR6", "Ray tracing"]}),
    ("componente", "Tarjeta de video RTX 4070 Ti", 6100, 2, 1, {
        "tipo": "tarjeta_video", "consumo_w": 285, "longitud_mm": 336, "caracteristicas": ["12 GB GDDR6X", "DLSS 3"]}),
    # Fuentes de poder
    ("componente", "Fuente EVGA 500 W 80+ Bronze", 320, 9, 3, {
        "tipo": "fuente_poder", "potencia_w": 500, "caracteristicas": ["500 W", "Certificación 80+ Bronze"]}),
    ("componente", "Fuente Corsair 750 W 80+ Gold", 690, 5, 2, {
        "tipo": "fuente_poder", "potencia_w": 750, "caracteristicas": ["750 W", "Certificación 80+ Gold", "Modular"]}),
    # Gabinetes
    ("componente", "Gabinete Aigo Micro-ATX", 280, 6, 2, {
        "tipo": "gabinete", "factores": ["Micro-ATX", "Mini-ITX"], "longitud_gpu_max_mm": 280, "altura_cooler_max_mm": 160,
        "caracteristicas": ["Compacto", "Panel lateral de vidrio"]}),
    ("componente", "Gabinete Cooler Master NR600", 520, 4, 2, {
        "tipo": "gabinete", "factores": ["ATX", "Micro-ATX", "Mini-ITX"], "longitud_gpu_max_mm": 410, "altura_cooler_max_mm": 166,
        "caracteristicas": ["Mid-tower", "Frontal ventilado"]}),
    # Enfriadores
    ("componente", "Enfriador Cooler Master Hyper 212", 210, 8, 3, {
        "tipo": "enfriador", "sockets": ["AM4", "AM5", "LGA1700"], "altura_mm": 159,
        "caracteristicas": ["Torre con ventilador de 120 mm", "Pasta térmica incluida"]}),
]


def sembrar_catalogo_demo(servicios: Servicios) -> int:
    """Carga el catálogo de demostración si no hay ningún producto. Devuelve cuántos registró."""
    if servicios.consultar_catalogo.ejecutar():
        return 0
    cargados = 0
    for categoria, nombre, precio, stock, minimo, atributos in CATALOGO_DEMO:
        atributos = dict(atributos)
        texto = "\n".join(atributos.pop("caracteristicas", []))
        servicios.registrar_producto.ejecutar(
            categoria, nombre, precio, stock, minimo, atributos, caracteristicas=texto,
        )
        cargados += 1
    return cargados


CLIENTES_DEMO = [
    # nombre, documento, teléfono, garante, teléfono del garante (el garante es opcional: solo para crédito)
    ("Marco Rojas", "4567890 CB", "70712345", "Elena Rojas", "71198765"),
    ("Yolanda Terán", "6789012 CB", "76543210", "Jorge Terán", "72233445"),
    ("Iván Choque", "8901234 LP", "68899001", "Rosa Choque", "73344556"),
    ("Camila Vargas", "9012345 CB", "77001122", "", ""),
]


def sembrar_clientes_demo(servicios: Servicios) -> int:
    """Carga clientes de demostración si todavía no hay ninguno."""
    if servicios.listar_clientes.ejecutar():
        return 0
    for datos in CLIENTES_DEMO:
        servicios.registrar_cliente.ejecutar(*datos)
    return len(CLIENTES_DEMO)
