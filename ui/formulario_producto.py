"""Formulario de producto compartido por el alta (encargado, administrador) y la edición (administrador).

Dibuja las dos tarjetas (datos + foto y características) y los campos técnicos que corresponden al tipo
de componente, a partir de `domain/value_objects/componentes.py`.
"""
from types import SimpleNamespace
from typing import Optional

from nicegui import ui

from domain.entities.producto import Producto
from domain.value_objects.categoria import Categoria
from domain.value_objects.componentes import (
    LISTA, MULTIOPCIONES, NUMERO, OPCIONES, SI_NO, TIPOS_COMPONENTE,
)
from ui.imagenes import guardar_subida, url_imagen
from ui.layout import tarjeta, vacio

CATEGORIAS = {c.value: c.value.capitalize() for c in Categoria}
TIPOS = {clave: t.etiqueta for clave, t in TIPOS_COMPONENTE.items()}


def _numero(valor):
    """Los números del formulario llegan como float: 65.0 se guarda como 65."""
    if valor in (None, ""):
        return None
    valor = float(valor)
    return int(valor) if valor.is_integer() else valor


def construir_formulario(producto: Optional[Producto] = None) -> SimpleNamespace:
    """Crea el formulario dentro de la página actual. Con `producto` queda en modo edición."""
    editando = producto is not None
    f = {
        "categoria": producto.categoria.value if editando else "accesorio",
        "tipo": (producto.atributos or {}).get("tipo", "procesador") if editando else "procesador",
        "imagen": producto.imagen if editando else None,
    }
    # valores de las especificaciones técnicas (clave -> valor); se conservan al cambiar de tipo
    atributos: dict = dict(producto.atributos or {}) if editando else {}

    @ui.refreshable
    def extras():
        if f["categoria"] != "componente":
            return
        ui.select(TIPOS, value=f["tipo"], label="Tipo de componente",
                  on_change=lambda e: (f.update(tipo=e.value), especificaciones.refresh())) \
            .props("outlined dense").classes("w-full")
        especificaciones()

    @ui.refreshable
    def especificaciones():
        tipo = TIPOS_COMPONENTE.get(f["tipo"])
        if tipo is None:
            return
        ui.label("Especificaciones técnicas (se usan para verificar la compatibilidad)") \
            .classes("text-sm font-semibold text-slate-600 mt-1")
        for campo in tipo.campos:
            valor = atributos.get(campo.clave)
            ayuda = f' hint="{campo.ayuda}"' if campo.ayuda else ""

            def poner(e, clave=campo.clave, tipo_campo=campo.tipo):
                if tipo_campo == NUMERO:
                    atributos[clave] = _numero(e.value)
                elif tipo_campo == LISTA:
                    atributos[clave] = [x.strip() for x in (e.value or "").split(",") if x.strip()]
                else:
                    atributos[clave] = e.value

            if campo.tipo == NUMERO:
                ui.number(campo.etiqueta, value=valor, min=0, on_change=poner).props("outlined dense" + ayuda).classes("w-full")
            elif campo.tipo == SI_NO:
                ui.checkbox(campo.etiqueta, value=bool(valor), on_change=poner)
                atributos.setdefault(campo.clave, bool(valor))
            elif campo.tipo == OPCIONES:
                ui.select(list(campo.opciones), value=valor, label=campo.etiqueta, clearable=True, on_change=poner) \
                    .props("outlined dense").classes("w-full")
            elif campo.tipo == MULTIOPCIONES:
                ui.select(list(campo.opciones), value=list(valor or []), label=campo.etiqueta, multiple=True,
                          on_change=poner).props("outlined dense use-chips").classes("w-full")
            elif campo.tipo == LISTA:
                texto = ", ".join(valor) if isinstance(valor, (list, tuple)) else (valor or "")
                ui.input(campo.etiqueta, value=texto, on_change=poner).props("outlined dense" + ayuda).classes("w-full")
            else:
                ui.input(campo.etiqueta, value=valor or "", on_change=poner).props("outlined dense" + ayuda).classes("w-full")

    @ui.refreshable
    def vista_previa():
        if f["imagen"]:
            ui.image(url_imagen(f["imagen"])).props("fit=contain ratio=1.333").classes("w-full rounded-lg bg-slate-100")
        else:
            vacio("add_photo_alternate", "Sin foto: se mostrará una ilustración automática.")

    def cambiar_categoria(e):
        f["categoria"] = e.value
        extras.refresh()

    async def subir(e):
        nombre_archivo = await guardar_subida(e)
        if nombre_archivo is None:
            ui.notify("Formato no permitido. Usa PNG, JPG, WEBP o GIF.", type="negative")
            return
        f["imagen"] = nombre_archivo
        vista_previa.refresh()
        ui.notify("Imagen cargada.", type="positive")

    def quitar_foto():
        f["imagen"] = None
        vista_previa.refresh()

    with ui.row().classes("w-full gap-5 items-start"):
        with tarjeta("flex-1").style("min-width:320px"):
            ui.label("Datos del producto").classes("text-lg font-semibold text-slate-700")
            categoria = ui.select(CATEGORIAS, value=f["categoria"], label="Categoría", on_change=cambiar_categoria) \
                .props("outlined dense").classes("w-full")
            if editando:
                categoria.disable()           # la categoría de un producto ya registrado no cambia
            nombre = ui.input("Nombre", value=producto.nombre if editando else "").props("outlined dense").classes("w-full")
            with ui.row().classes("w-full gap-3 no-wrap"):
                precio = ui.number("Precio (Bs)", value=producto.precio if editando else None, min=0, format="%.2f") \
                    .props("outlined dense").classes("flex-1")
                stock = ui.number("Stock actual" if editando else "Stock inicial", value=producto.stock if editando else 0,
                                  min=0, precision=0).props("outlined dense").classes("flex-1")
                minimo = ui.number("Stock mínimo", value=producto.stock_minimo if editando else 0,
                                   min=0, precision=0).props("outlined dense").classes("flex-1")
            extras()
        with tarjeta("flex-1").style("min-width:320px"):
            ui.label("Foto y características").classes("text-lg font-semibold text-slate-700")
            vista_previa()
            ui.label("Imagen de referencia (opcional)" if not editando else "Cambiar la imagen (opcional)") \
                .classes("text-sm text-slate-500")
            subidor = ui.upload(on_upload=subir, auto_upload=True, max_file_size=5_000_000,
                                on_rejected=lambda _: ui.notify("La imagen supera los 5 MB.", type="negative")) \
                .props('flat bordered accept="image/*"').classes("w-full")
            if editando:
                ui.button("Quitar la foto", icon="hide_image", on_click=quitar_foto).props("flat no-caps dense color=negative")
            detalle = ui.textarea("Características (opcional)", value=producto.caracteristicas if editando else "") \
                .props("outlined autogrow").classes("w-full")

    def valores() -> Optional[dict]:
        """Datos listos para el caso de uso, o None si falta nombre o precio (ya avisó al usuario)."""
        if precio.value is None or not (nombre.value or "").strip():
            ui.notify("Complete nombre y precio.", type="warning")
            return None
        attrs: dict = {}
        if f["categoria"] == "componente":
            tipo = TIPOS_COMPONENTE.get(f["tipo"])
            attrs["tipo"] = f["tipo"]
            for campo in (tipo.campos if tipo else ()):
                valor = atributos.get(campo.clave)
                if valor not in (None, "", []):
                    attrs[campo.clave] = valor
        return dict(
            nombre=nombre.value, precio=float(precio.value), stock=int(stock.value or 0),
            stock_minimo=int(minimo.value or 0), atributos=attrs,
            caracteristicas=detalle.value or "", imagen=f["imagen"],
        ) | ({} if editando else {"categoria": f["categoria"]})

    def reiniciar() -> None:
        nombre.value, precio.value, stock.value, minimo.value, detalle.value = "", None, 0, 0, ""
        atributos.clear()
        f["imagen"] = None
        subidor.reset()
        vista_previa.refresh()
        extras.refresh()

    return SimpleNamespace(valores=valores, reiniciar=reiniciar, estado=f)
