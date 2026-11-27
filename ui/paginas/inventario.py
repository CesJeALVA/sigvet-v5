from nicegui import ui

from bootstrap import Servicios
from domain.exceptions import ErrorDominio
from domain.permisos import Permiso, tiene_permiso
from domain.value_objects.categoria import Categoria
from domain.value_objects.componentes import TIPOS_COMPONENTE
from ui.formulario_producto import CATEGORIAS, construir_formulario
from ui.imagenes import eliminar_imagen
from ui.layout import (
    ESTILO_CATEGORIA, bs, caracteristicas, dialogo_detalle, ejecutar_seguro, encabezado_pagina, imagen_producto,
    requiere, tabla, tarjeta, tarjeta_producto, vacio,
)
from ui.sesion import rol_actual

ORDENES = {
    "nombre": "Nombre (A-Z)",
    "precio_asc": "Precio: menor a mayor",
    "precio_desc": "Precio: mayor a menor",
    "stock": "Menos stock primero",
}


def _ordenar(productos, criterio: str):
    if criterio == "precio_asc":
        return sorted(productos, key=lambda p: p.precio)
    if criterio == "precio_desc":
        return sorted(productos, key=lambda p: -p.precio)
    if criterio == "stock":
        return sorted(productos, key=lambda p: p.stock)
    return sorted(productos, key=lambda p: p.nombre.lower())


def registrar(s: Servicios) -> None:
    # ---------------- RF-02: catálogo ----------------
    @ui.page("/catalogo")
    @requiere(Permiso.CONSULTAR_CATALOGO)
    def catalogo():
        puede_editar = tiene_permiso(rol_actual(), Permiso.EDITAR_PRODUCTO)
        encabezado_pagina("Catálogo de productos", "Explora el inventario con foto y características de cada producto",
                          "storefront")
        if puede_editar:
            ui.label("Como administrador, abre un producto y pulsa «Editar producto» para cambiar su precio, "
                     "características o imagen.").classes("text-sm text-slate-500")
        filtros = {"categoria": None, "texto": "", "disponibles": False, "orden": "nombre"}
        mostrar_detalle = dialogo_detalle(puede_editar)

        @ui.refreshable
        def botones_categoria():
            with ui.row().classes("gap-2"):
                for clave, etiqueta in [(None, "Todas"), *CATEGORIAS.items()]:
                    activo = filtros["categoria"] == clave
                    icono = "apps" if clave is None else ESTILO_CATEGORIA[Categoria(clave)][0]
                    ui.button(etiqueta, icon=icono, on_click=lambda c=clave: elegir_categoria(c)) \
                        .props("no-caps " + ("unelevated color=primary" if activo else "outline color=grey-7")) \
                        .classes("sg-pill")

        @ui.refreshable
        def galeria():
            productos = _ordenar(s.consultar_catalogo.ejecutar(
                categoria=filtros["categoria"], solo_disponibles=filtros["disponibles"],
                texto=filtros["texto"] or "",
            ), filtros["orden"])
            valor = sum(p.precio * p.stock for p in productos)
            ui.label(f"{len(productos)} producto(s) · valor en inventario {bs(valor)}").classes("text-sm text-slate-500")
            if not productos:
                vacio("search_off", "No hay productos que coincidan con el filtro.")
                return
            with ui.row().classes("gap-5 w-full"):
                for p in productos:
                    tarjeta_producto(p, mostrar_detalle)

        def elegir_categoria(clave):
            filtros["categoria"] = clave
            botones_categoria.refresh()
            galeria.refresh()

        def actualizar(clave):
            def _(e):
                filtros[clave] = e.value
                galeria.refresh()
            return _

        with tarjeta("w-full"):
            botones_categoria()
            with ui.row().classes("items-center gap-4 w-full"):
                buscar = ui.input("Buscar por nombre", on_change=actualizar("texto")) \
                    .props("outlined dense clearable").classes("w-64")
                with buscar.add_slot("prepend"):
                    ui.icon("search")
                ui.select(ORDENES, value="nombre", label="Ordenar por", on_change=actualizar("orden")) \
                    .props("outlined dense").classes("w-56")
                ui.checkbox("Solo con stock", on_change=actualizar("disponibles"))
        galeria()

    # ---------------- RF-01: alta de productos ----------------
    @ui.page("/productos/nuevo")
    @requiere(Permiso.REGISTRAR_PRODUCTO)
    def nuevo_producto():
        encabezado_pagina("Registrar producto", "Datos, foto de referencia y características", "add_box")
        formulario = construir_formulario()

        def guardar():
            datos = formulario.valores()
            if datos is None:
                return
            if ejecutar_seguro(lambda: s.registrar_producto.ejecutar(**datos), exito="Producto registrado."):
                formulario.reiniciar()

        ui.button("Guardar producto", icon="save", on_click=guardar).props("no-caps unelevated size=lg")

    # ---------------- Edición del catálogo (administrador) ----------------
    @ui.page("/productos/{producto_id}/editar")
    @requiere(Permiso.EDITAR_PRODUCTO)
    def editar_producto(producto_id: int):
        try:
            producto = s.consultar_catalogo.obtener(producto_id)
        except ErrorDominio as e:
            with tarjeta("w-full"):
                vacio("search_off", str(e))
            ui.button("Volver al catálogo", icon="arrow_back", on_click=lambda: ui.navigate.to("/catalogo")) \
                .props("flat no-caps")
            return
        encabezado_pagina(f"Editar: {producto.nombre}", "Cambia el precio, las características, la imagen o el stock",
                          "edit")
        formulario = construir_formulario(producto)

        def guardar():
            datos = formulario.valores()
            if datos is None:
                return
            if ejecutar_seguro(lambda: s.actualizar_producto.ejecutar(producto_id, **datos), exito="Producto actualizado."):
                if producto.imagen and producto.imagen != datos["imagen"]:
                    eliminar_imagen(producto.imagen)      # la foto anterior ya no la usa nadie
                ui.navigate.to("/catalogo")

        with ui.row().classes("gap-3"):
            ui.button("Guardar cambios", icon="save", on_click=guardar).props("no-caps unelevated size=lg")
            ui.button("Cancelar", icon="close", on_click=lambda: ui.navigate.to("/catalogo")).props("flat no-caps size=lg")

    # ---------------- RF-03: armado de PC y compatibilidad ----------------
    @ui.page("/compatibilidad")
    @requiere(Permiso.ARMAR_PC)
    def compatibilidad():
        encabezado_pagina("Armado de PC", "Elige las piezas y comprueba que funcionen juntas", "developer_board")
        componentes = s.consultar_catalogo.ejecutar(categoria="componente")
        por_id = {c.id: c for c in componentes}
        selectores: dict[str, ui.select] = {}

        def opciones(tipo: str) -> dict:
            return {c.id: f"{c.nombre} · {bs(c.precio)}" + (" · AGOTADO" if c.stock <= 0 else "")
                    for c in sorted(componentes, key=lambda c: c.nombre) if c.tipo == tipo}

        @ui.refreshable
        def resultado(informe=None, ids=()):
            if informe is None:
                return
            # Piezas elegidas
            with ui.row().classes("gap-4"):
                for pid in ids:
                    c = por_id.get(pid)
                    if c is None:
                        continue
                    with ui.card().props("flat bordered").classes("w-44 p-0 gap-0"):
                        ui.image(imagen_producto(c)).props("fit=contain ratio=1.333").classes("w-full")
                        with ui.column().classes("p-2 gap-1"):
                            ui.label(TIPOS_COMPONENTE[c.tipo].etiqueta).classes("text-xs text-slate-400")
                            ui.label(c.nombre).classes("text-sm font-semibold")
                            ui.label(bs(c.precio)).classes("text-sm text-primary font-bold")
            # Veredicto
            if not informe.compatible:
                icono, color, texto = "error", "text-negative", "✘ Hay incompatibilidades:"
            elif not informe.completa:
                icono, color, texto = "info", "text-warning", "Sin incompatibilidades, pero el armado todavía está incompleto."
            else:
                icono, color, texto = "check_circle", "text-positive", "✔ Armado completo y compatible: la PC se puede armar."
            with ui.row().classes("items-center gap-2"):
                ui.icon(icono, size="28px").classes(color)
                ui.label(texto).classes(f"{color} text-lg")
            for problema in informe.problemas:
                ui.label(f"• {problema}").classes("text-negative")
            if informe.faltantes:
                ui.label("Faltan por elegir: " + ", ".join(informe.faltantes) + ".").classes("text-slate-700")
            if informe.advertencias:
                ui.label("A tener en cuenta:").classes("text-sm font-semibold text-warning mt-1")
                for aviso in informe.advertencias:
                    ui.label(f"• {aviso}").classes("text-sm text-slate-600")
            # Datos del armado
            with ui.row().classes("gap-6 mt-2"):
                ui.label(f"Precio total de las piezas: {bs(informe.precio_total)}").classes("text-lg font-bold text-slate-800")
                if informe.consumo_estimado_w is not None:
                    fuente = f" · fuente de {informe.potencia_fuente_w} W" if informe.potencia_fuente_w else ""
                    ui.label(f"Consumo estimado: {informe.consumo_estimado_w} W{fuente}").classes("text-slate-600")

        def elegidas() -> list[int]:
            ids: list[int] = []
            for sel in selectores.values():
                valor = sel.value
                if isinstance(valor, list):
                    ids += valor
                elif valor is not None:
                    ids.append(valor)
            return ids

        def verificar():
            ids = elegidas()
            informe = ejecutar_seguro(lambda: s.verificar_compatibilidad.ejecutar(ids))
            resultado.refresh(informe, ids)

        def limpiar():
            for clave, sel in selectores.items():
                sel.set_value([] if TIPOS_COMPONENTE[clave].multiple else None)
            resultado.refresh(None, ())

        with tarjeta("w-full"):
            ui.label("Piezas de la PC").classes("text-lg font-semibold text-slate-700")
            ui.label("Las marcadas con * son imprescindibles. Memoria y discos admiten más de una pieza.") \
                .classes("text-sm text-slate-500")
            with ui.row().classes("w-full gap-4"):
                for clave, tipo in TIPOS_COMPONENTE.items():
                    etiqueta = tipo.etiqueta + (" *" if tipo.requerido else "")
                    selector = ui.select(opciones(clave), multiple=tipo.multiple, label=etiqueta, clearable=True,
                                         value=[] if tipo.multiple else None)
                    selector.props("outlined dense use-chips" if tipo.multiple else "outlined dense")
                    selector.classes("flex-1").style("min-width:300px")
                    selectores[clave] = selector
            with ui.row().classes("gap-3"):
                ui.button("Verificar compatibilidad", icon="rule", on_click=verificar).props("no-caps unelevated")
                ui.button("Limpiar", icon="restart_alt", on_click=limpiar).props("flat no-caps")
            resultado()
        if not componentes:
            with tarjeta("w-full"):
                vacio("memory", "Todavía no hay componentes registrados en el catálogo.")

    # ---------------- RF-08: stock bajo ----------------
    @ui.page("/stock-bajo")
    @requiere(Permiso.VER_STOCK_BAJO)
    def stock_bajo():
        encabezado_pagina("Alertas de stock bajo", "Productos que ya llegaron a su mínimo y conviene reponer", "inventory")
        productos = s.consultar_stock_bajo.ejecutar()
        if not productos:
            with tarjeta("w-full"):
                vacio("task_alt", "Todos los productos están sobre su stock mínimo.")
            return
        columnas = [
            {"name": "nombre", "label": "Producto", "field": "nombre", "align": "left"},
            {"name": "categoria", "label": "Categoría", "field": "categoria", "align": "left"},
            {"name": "stock", "label": "Stock", "field": "stock", "align": "right"},
            {"name": "minimo", "label": "Mínimo", "field": "minimo", "align": "right"},
            {"name": "faltan", "label": "Unidades bajo el mínimo", "field": "faltan", "align": "right"},
        ]
        filas = [
            {"id": p.id, "nombre": p.nombre, "categoria": p.categoria.value, "stock": p.stock,
             "minimo": p.stock_minimo, "faltan": max(0, -p.urgencia), "img": imagen_producto(p)}
            for p in productos
        ]
        t = tabla(columnas, filas, "id")
        t.add_slot("body-cell-nombre", """
            <q-td :props="props">
              <div class="row items-center no-wrap" style="gap:12px">
                <q-img :src="props.row.img" fit="contain" style="width:64px;height:48px;border-radius:10px;background:#f1f5f9"/>
                <span class="text-weight-medium">{{ props.value }}</span>
              </div>
            </q-td>""")
        t.add_slot("body-cell-faltan", """
            <q-td :props="props">
              <q-badge :color="props.value > 0 ? 'negative' : 'warning'" :label="props.value" />
            </q-td>""")
