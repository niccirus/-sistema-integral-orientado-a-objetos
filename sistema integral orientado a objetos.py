"""
Software FJ - Módulo de Servicios
==================================
Define la clase abstracta Servicio y las tres especializaciones:
  • ReservaSala       – Reserva de salas de reunión/conferencias
  • AlquilerEquipo    – Alquiler de equipos tecnológicos
  • AsesoriaespeciAlizada – Asesorías profesionales especializadas

Todos implementan polimorfismo completo: calcular_costo, describir,
validar_parametros y métodos sobrecargados de costo con impuestos/descuentos.
"""

from abc import ABC, abstractmethod
from enum import Enum
from typing import Optional

from entidades import EntidadSistema
from excepciones import (
    ServicioNoDisponibleError,
    ParametroServicioInvalidoError,
    CapacidadExcedidaError,
    DescuentoInvalidoError,
    ImpuestoInvalidoError,
)
from logger import GestorLog


# ─────────────────────────────────────────────────────────────────────────────
# ENUMERACIONES
# ─────────────────────────────────────────────────────────────────────────────

class EstadoServicio(Enum):
    DISPONIBLE  = "Disponible"
    MANTENIMIENTO = "En mantenimiento"
    AGOTADO     = "Sin disponibilidad"
    SUSPENDIDO  = "Suspendido temporalmente"


class NivelAsesoria(Enum):
    BASICO      = "Básico"
    INTERMEDIO  = "Intermedio"
    AVANZADO    = "Avanzado"
    EXPERTO     = "Experto"


# ─────────────────────────────────────────────────────────────────────────────
# CLASE ABSTRACTA SERVICIO
# ─────────────────────────────────────────────────────────────────────────────

class Servicio(EntidadSistema, ABC):
    """
    Clase abstracta base para todos los servicios de Software FJ.

    Define el contrato que deben cumplir los servicios:
    - calcular_costo(duracion_horas)          → costo base
    - calcular_costo_con_impuesto(...)        → costo + IVA  [SOBRECARGA 1]
    - calcular_costo_con_descuento(...)       → costo − descuento  [SOBRECARGA 2]
    - calcular_costo_total(...)               → costo + IVA − descuento  [SOBRECARGA 3]
    - describir()                             → descripción legible
    - validar_parametros(duracion, **kwargs)  → validación de parámetros
    """

    TASA_IVA_PREDETERMINADA: float = 19.0  # IVA Colombia 19 %

    def __init__(
        self,
        nombre: str,
        descripcion: str,
        precio_hora: float,
        estado: EstadoServicio = EstadoServicio.DISPONIBLE,
        id_servicio: Optional[str] = None,
    ):
        super().__init__(id_entidad=id_servicio)
        self._nombre: str = ""
        self._descripcion: str = ""
        self._precio_hora: float = 0.0
        self._estado: EstadoServicio = estado
        self._total_reservas: int = 0

        self.nombre = nombre
        self.descripcion = descripcion
        self.precio_hora = precio_hora

    # ── Properties ────────────────────────────────────────────────────────────

    @property
    def nombre(self) -> str:
        return self._nombre

    @nombre.setter
    def nombre(self, valor: str) -> None:
        if not isinstance(valor, str) or not valor.strip():
            raise ParametroServicioInvalidoError("nombre", valor, "no puede estar vacío")
        self._nombre = valor.strip()

    @property
    def descripcion(self) -> str:
        return self._descripcion

    @descripcion.setter
    def descripcion(self, valor: str) -> None:
        self._descripcion = str(valor).strip()

    @property
    def precio_hora(self) -> float:
        return self._precio_hora

    @precio_hora.setter
    def precio_hora(self, valor: float) -> None:
        try:
            valor = float(valor)
        except (TypeError, ValueError):
            raise ParametroServicioInvalidoError(
                "precio_hora", valor, "debe ser un número positivo"
            )
        if valor <= 0:
            raise ParametroServicioInvalidoError(
                "precio_hora", valor, "debe ser mayor que 0"
            )
        self._precio_hora = valor

    @property
    def estado(self) -> EstadoServicio:
        return self._estado

    @property
    def disponible(self) -> bool:
        return self._estado == EstadoServicio.DISPONIBLE

    @property
    def total_reservas(self) -> int:
        return self._total_reservas

    # ── Gestión de estado ─────────────────────────────────────────────────────

    def cambiar_estado(self, nuevo_estado: EstadoServicio) -> None:
        """Cambia el estado operativo del servicio."""
        anterior = self._estado
        self._estado = nuevo_estado
        GestorLog.info(
            f"Servicio '{self._nombre}' (ID={self.id}): "
            f"estado cambiado {anterior.value} → {nuevo_estado.value}",
            modulo="Servicio"
        )

    def incrementar_reservas(self) -> None:
        """Aumenta el contador de reservas del servicio."""
        self._total_reservas += 1

    def verificar_disponibilidad(self) -> None:
        """
        Lanza ServicioNoDisponibleError si el servicio no está disponible.
        Se llama antes de crear cualquier reserva.
        """
        if not self.disponible:
            raise ServicioNoDisponibleError(self._nombre, self._estado.value)

    # ── Métodos abstractos (contrato de subclases) ────────────────────────────

    @abstractmethod
    def calcular_costo(self, duracion_horas: float) -> float:
        """Calcula el costo base según la duración en horas."""

    @abstractmethod
    def describir(self) -> str:
        """Describe el servicio con sus características específicas."""

    @abstractmethod
    def validar_parametros(self, duracion_horas: float, **kwargs) -> None:
        """
        Valida parámetros específicos del servicio antes de reservar.
        Lanza excepción si algún parámetro es inválido.
        """

    # ── Métodos sobrecargados de cálculo ──────────────────────────────────────

    def calcular_costo_con_impuesto(
        self,
        duracion_horas: float,
        tasa_impuesto: Optional[float] = None,
    ) -> float:
        """
        [SOBRECARGA 1] Calcula el costo base más impuesto.

        Args:
            duracion_horas: Duración de uso en horas.
            tasa_impuesto: Porcentaje de impuesto (predeterminado: IVA Colombia 19%).

        Returns:
            Costo total con impuesto incluido.
        """
        try:
            tasa = tasa_impuesto if tasa_impuesto is not None else self.TASA_IVA_PREDETERMINADA
            tasa = float(tasa)
            if tasa < 0:
                raise ImpuestoInvalidoError(tasa)
            costo_base = self.calcular_costo(duracion_horas)
            return round(costo_base * (1 + tasa / 100), 2)
        except ImpuestoInvalidoError:
            raise
        except Exception as e:
            raise ImpuestoInvalidoError(tasa_impuesto) from e

    def calcular_costo_con_descuento(
        self,
        duracion_horas: float,
        descuento_porcentaje: float = 0.0,
    ) -> float:
        """
        [SOBRECARGA 2] Calcula el costo base menos un descuento porcentual.

        Args:
            duracion_horas: Duración de uso en horas.
            descuento_porcentaje: Porcentaje de descuento (0–100).

        Returns:
            Costo con descuento aplicado.
        """
        try:
            descuento = float(descuento_porcentaje)
            if not (0 <= descuento <= 100):
                raise DescuentoInvalidoError(descuento)
            costo_base = self.calcular_costo(duracion_horas)
            return round(costo_base * (1 - descuento / 100), 2)
        except DescuentoInvalidoError:
            raise
        except Exception as e:
            raise DescuentoInvalidoError(descuento_porcentaje) from e

    def calcular_costo_total(
        self,
        duracion_horas: float,
        tasa_impuesto: Optional[float] = None,
        descuento_porcentaje: float = 0.0,
    ) -> dict:
        """
        [SOBRECARGA 3] Calcula el desglose financiero completo.

        Args:
            duracion_horas: Duración de uso en horas.
            tasa_impuesto: Tasa de IVA (predeterminado: 19%).
            descuento_porcentaje: Descuento porcentual (0–100).

        Returns:
            Diccionario con costo_base, descuento_valor, subtotal,
            impuesto_valor y total_final.
        """
        tasa = tasa_impuesto if tasa_impuesto is not None else self.TASA_IVA_PREDETERMINADA
        try:
            tasa = float(tasa)
            descuento = float(descuento_porcentaje)
            if tasa < 0:
                raise ImpuestoInvalidoError(tasa)
            if not (0 <= descuento <= 100):
                raise DescuentoInvalidoError(descuento)

            costo_base = self.calcular_costo(duracion_horas)
            descuento_valor = round(costo_base * descuento / 100, 2)
            subtotal = round(costo_base - descuento_valor, 2)
            impuesto_valor = round(subtotal * tasa / 100, 2)
            total_final = round(subtotal + impuesto_valor, 2)

            return {
                "servicio": self._nombre,
                "duracion_horas": duracion_horas,
                "precio_hora": self._precio_hora,
                "costo_base": costo_base,
                "descuento_pct": descuento,
                "descuento_valor": descuento_valor,
                "subtotal": subtotal,
                "impuesto_pct": tasa,
                "impuesto_valor": impuesto_valor,
                "total_final": total_final,
            }
        except (ImpuestoInvalidoError, DescuentoInvalidoError):
            raise

    # ── Implementación de métodos abstractos de EntidadSistema ───────────────

    def validar(self) -> bool:
        assert self._nombre, "nombre vacío"
        assert self._precio_hora > 0, "precio_hora inválido"
        return True

    def a_diccionario(self) -> dict:
        return {
            "id": self.id,
            "tipo": self.__class__.__name__,
            "nombre": self._nombre,
            "descripcion": self._descripcion,
            "precio_hora": self._precio_hora,
            "estado": self._estado.value,
            "total_reservas": self._total_reservas,
            "fecha_creacion": self.fecha_creacion_str,
        }

    def __str__(self) -> str:
        return (
            f"[{self.__class__.__name__} ID={self.id}] {self._nombre} | "
            f"${self._precio_hora:,.2f}/h | Estado: {self._estado.value}"
        )


# ─────────────────────────────────────────────────────────────────────────────
# SERVICIO 1: RESERVA DE SALA
# ─────────────────────────────────────────────────────────────────────────────

class ReservaSala(Servicio):
    """
    Servicio de reserva de salas de reunión y conferencias.

    Parámetros adicionales:
        capacidad_maxima  - Aforo máximo de personas
        equipamiento      - Lista de equipamiento incluido
        piso              - Número de piso donde se ubica la sala
    """

    _DURACION_MINIMA: float = 1.0   # horas
    _DURACION_MAXIMA: float = 12.0  # horas

    def __init__(
        self,
        nombre: str,
        capacidad_maxima: int,
        piso: int,
        precio_hora: float,
        equipamiento: Optional[list] = None,
        estado: EstadoServicio = EstadoServicio.DISPONIBLE,
        id_servicio: Optional[str] = None,
    ):
        descripcion = (
            f"Sala para hasta {capacidad_maxima} personas, piso {piso}. "
            f"Equipamiento: {', '.join(equipamiento or ['básico'])}."
        )
        super().__init__(nombre, descripcion, precio_hora, estado, id_servicio)

        if not isinstance(capacidad_maxima, int) or capacidad_maxima < 1:
            raise ParametroServicioInvalidoError(
                "capacidad_maxima", capacidad_maxima, "debe ser entero >= 1"
            )
        if not isinstance(piso, int) or piso < 1:
            raise ParametroServicioInvalidoError("piso", piso, "debe ser entero >= 1")

        self.__capacidad_maxima: int = capacidad_maxima
        self.__piso: int = piso
        self.__equipamiento: list = list(equipamiento) if equipamiento else ["básico"]

        GestorLog.info(
            f"Servicio creado: ReservaSala '{nombre}' | "
            f"cap={capacidad_maxima} | piso={piso} | ${precio_hora}/h",
            modulo="Servicio"
        )

    @property
    def capacidad_maxima(self) -> int:
        return self.__capacidad_maxima

    @property
    def piso(self) -> int:
        return self.__piso

    @property
    def equipamiento(self) -> list:
        return self.__equipamiento.copy()

    # ── Polimorfismo ─────────────────────────────────────────────────────────

    def calcular_costo(self, duracion_horas: float) -> float:
        """
        Costo = precio_hora × duración.
        Aplica tarifa reducida 10% para reservas ≥ 8 horas.
        """
        self.validar_parametros(duracion_horas)
        duracion_horas = float(duracion_horas)
        costo = self._precio_hora * duracion_horas
        if duracion_horas >= 8:
            costo *= 0.90  # 10% descuento por uso prolongado
            GestorLog.debug(
                f"Sala '{self._nombre}': descuento 10% por reserva de día completo",
                modulo="ReservaSala"
            )
        return round(costo, 2)

    def describir(self) -> str:
        equipos = ", ".join(self.__equipamiento)
        return (
            f"═══ SALA DE REUNIONES ═══\n"
            f"  Nombre       : {self._nombre}\n"
            f"  ID           : {self.id}\n"
            f"  Capacidad    : {self.__capacidad_maxima} personas\n"
            f"  Piso         : {self.__piso}\n"
            f"  Equipamiento : {equipos}\n"
            f"  Precio/hora  : ${self._precio_hora:,.2f}\n"
            f"  Estado       : {self._estado.value}\n"
            f"  Nota         : Reservas ≥ 8h incluyen 10% de descuento"
        )

    def validar_parametros(self, duracion_horas: float, **kwargs) -> None:
        """Valida duración y número de asistentes."""
        try:
            duracion_horas = float(duracion_horas)
        except (TypeError, ValueError):
            raise ParametroServicioInvalidoError(
                "duracion_horas", duracion_horas, "debe ser numérico"
            )

        if not (self._DURACION_MINIMA <= duracion_horas <= self._DURACION_MAXIMA):
            raise ParametroServicioInvalidoError(
                "duracion_horas", duracion_horas,
                f"entre {self._DURACION_MINIMA}h y {self._DURACION_MAXIMA}h"
            )

        asistentes = kwargs.get("asistentes")
        if asistentes is not None:
            try:
                asistentes = int(asistentes)
            except (TypeError, ValueError):
                raise ParametroServicioInvalidoError(
                    "asistentes", asistentes, "debe ser entero"
                )
            if asistentes > self.__capacidad_maxima:
                raise CapacidadExcedidaError(
                    self._nombre, self.__capacidad_maxima, asistentes
                )
            if asistentes < 1:
                raise ParametroServicioInvalidoError(
                    "asistentes", asistentes, "debe ser al menos 1"
                )

    def a_diccionario(self) -> dict:
        base = super().a_diccionario()
        base.update({
            "capacidad_maxima": self.__capacidad_maxima,
            "piso": self.__piso,
            "equipamiento": self.__equipamiento,
        })
        return base


# ─────────────────────────────────────────────────────────────────────────────
# SERVICIO 2: ALQUILER DE EQUIPO
# ─────────────────────────────────────────────────────────────────────────────

class AlquilerEquipo(Servicio):
    """
    Servicio de alquiler de equipos tecnológicos.

    Parámetros adicionales:
        tipo_equipo       - Categoría del equipo (laptop, proyector, servidor...)
        unidades_stock    - Unidades disponibles para alquiler
        requiere_capacitacion - Si el equipo requiere inducción previa
    """

    _DURACION_MINIMA: float = 0.5   # 30 minutos
    _DURACION_MAXIMA: float = 72.0  # 3 días

    def __init__(
        self,
        nombre: str,
        tipo_equipo: str,
        precio_hora: float,
        unidades_stock: int = 1,
        requiere_capacitacion: bool = False,
        estado: EstadoServicio = EstadoServicio.DISPONIBLE,
        id_servicio: Optional[str] = None,
    ):
        descripcion = (
            f"Alquiler de {tipo_equipo}. "
            f"Stock: {unidades_stock} unidad(es). "
            f"{'Requiere capacitación previa.' if requiere_capacitacion else ''}"
        )
        super().__init__(nombre, descripcion, precio_hora, estado, id_servicio)

        if not tipo_equipo or not isinstance(tipo_equipo, str):
            raise ParametroServicioInvalidoError(
                "tipo_equipo", tipo_equipo, "no puede estar vacío"
            )
        if not isinstance(unidades_stock, int) or unidades_stock < 0:
            raise ParametroServicioInvalidoError(
                "unidades_stock", unidades_stock, "debe ser entero >= 0"
            )

        self.__tipo_equipo: str = tipo_equipo.strip()
        self.__unidades_stock: int = unidades_stock
        self.__requiere_capacitacion: bool = requiere_capacitacion
        self.__unidades_prestadas: int = 0

        GestorLog.info(
            f"Servicio creado: AlquilerEquipo '{nombre}' | "
            f"tipo={tipo_equipo} | stock={unidades_stock} | ${precio_hora}/h",
            modulo="Servicio"
        )

    @property
    def tipo_equipo(self) -> str:
        return self.__tipo_equipo

    @property
    def unidades_disponibles(self) -> int:
        return self.__unidades_stock - self.__unidades_prestadas

    @property
    def requiere_capacitacion(self) -> bool:
        return self.__requiere_capacitacion

    def prestar_unidad(self) -> None:
        """Reduce el stock de unidades disponibles."""
        if self.unidades_disponibles < 1:
            raise ServicioNoDisponibleError(self._nombre, "sin unidades disponibles")
        self.__unidades_prestadas += 1

    def devolver_unidad(self) -> None:
        """Devuelve una unidad al inventario."""
        if self.__unidades_prestadas > 0:
            self.__unidades_prestadas -= 1

    # ── Polimorfismo ─────────────────────────────────────────────────────────

    def calcular_costo(self, duracion_horas: float) -> float:
        """
        Costo = precio_hora × duración.
        Aplica tarifa especial: >24h se cobra como días completos con 15% descuento.
        """
        self.validar_parametros(duracion_horas)
        duracion_horas = float(duracion_horas)
        if duracion_horas > 24:
            dias = duracion_horas / 24
            costo = self._precio_hora * 24 * dias * 0.85  # 15% descuento día completo
            GestorLog.debug(
                f"Equipo '{self._nombre}': tarifa diaria con 15% descuento",
                modulo="AlquilerEquipo"
            )
        else:
            costo = self._precio_hora * duracion_horas
        return round(costo, 2)

    def describir(self) -> str:
        cap = "Sí" if self.__requiere_capacitacion else "No"
        return (
            f"═══ ALQUILER DE EQUIPO ═══\n"
            f"  Nombre            : {self._nombre}\n"
            f"  ID                : {self.id}\n"
            f"  Tipo de equipo    : {self.__tipo_equipo}\n"
            f"  Precio/hora       : ${self._precio_hora:,.2f}\n"
            f"  Unidades totales  : {self.__unidades_stock}\n"
            f"  Disponibles       : {self.unidades_disponibles}\n"
            f"  Req. capacitación : {cap}\n"
            f"  Estado            : {self._estado.value}\n"
            f"  Nota              : Alquileres > 24h aplican 15% de descuento"
        )

    def validar_parametros(self, duracion_horas: float, **kwargs) -> None:
        """Valida duración y disponibilidad de unidades."""
        try:
            duracion_horas = float(duracion_horas)
        except (TypeError, ValueError):
            raise ParametroServicioInvalidoError(
                "duracion_horas", duracion_horas, "debe ser numérico"
            )

        if not (self._DURACION_MINIMA <= duracion_horas <= self._DURACION_MAXIMA):
            raise ParametroServicioInvalidoError(
                "duracion_horas", duracion_horas,
                f"entre {self._DURACION_MINIMA}h y {self._DURACION_MAXIMA}h"
            )

        unidades = kwargs.get("unidades", 1)
        try:
            unidades = int(unidades)
        except (TypeError, ValueError):
            raise ParametroServicioInvalidoError("unidades", unidades, "debe ser entero")

        if unidades < 1:
            raise ParametroServicioInvalidoError(
                "unidades", unidades, "debe ser al menos 1"
            )
        if unidades > self.unidades_disponibles:
            raise CapacidadExcedidaError(
                self._nombre, self.unidades_disponibles, unidades
            )

    def a_diccionario(self) -> dict:
        base = super().a_diccionario()
        base.update({
            "tipo_equipo": self.__tipo_equipo,
            "unidades_stock": self.__unidades_stock,
            "unidades_disponibles": self.unidades_disponibles,
            "requiere_capacitacion": self.__requiere_capacitacion,
        })
        return base


# ─────────────────────────────────────────────────────────────────────────────
# SERVICIO 3: ASESORÍA ESPECIALIZADA
# ─────────────────────────────────────────────────────────────────────────────

class AsesoriaEspecializada(Servicio):
    """
    Servicio de asesoría profesional especializada.

    Parámetros adicionales:
        area              - Área de especialización (TI, Legal, Financiero...)
        nivel             - Nivel de complejidad (NivelAsesoria enum)
        asesor            - Nombre del profesional asesor
        sesiones_max      - Máximo de sesiones permitidas por reserva
    """

    _DURACION_MINIMA: float = 1.0    # 1 hora
    _DURACION_MAXIMA: float = 8.0    # 1 día laboral

    # Multiplicadores de precio según nivel
    _MULTIPLICADORES = {
        NivelAsesoria.BASICO:      1.00,
        NivelAsesoria.INTERMEDIO:  1.40,
        NivelAsesoria.AVANZADO:    1.85,
        NivelAsesoria.EXPERTO:     2.50,
    }

    def __init__(
        self,
        nombre: str,
        area: str,
        nivel: NivelAsesoria,
        precio_hora: float,
        asesor: str,
        sesiones_max: int = 5,
        estado: EstadoServicio = EstadoServicio.DISPONIBLE,
        id_servicio: Optional[str] = None,
    ):
        descripcion = (
            f"Asesoría en {area} nivel {nivel.value}. "
            f"Asesor: {asesor}. Hasta {sesiones_max} sesiones."
        )
        super().__init__(nombre, descripcion, precio_hora, estado, id_servicio)

        if not area or not isinstance(area, str):
            raise ParametroServicioInvalidoError("area", area, "no puede estar vacío")
        if not isinstance(nivel, NivelAsesoria):
            raise ParametroServicioInvalidoError(
                "nivel", nivel, "debe ser instancia de NivelAsesoria"
            )
        if not asesor or not isinstance(asesor, str):
            raise ParametroServicioInvalidoError("asesor", asesor, "no puede estar vacío")
        if not isinstance(sesiones_max, int) or sesiones_max < 1:
            raise ParametroServicioInvalidoError(
                "sesiones_max", sesiones_max, "debe ser entero >= 1"
            )

        self.__area: str = area.strip()
        self.__nivel: NivelAsesoria = nivel
        self.__asesor: str = asesor.strip()
        self.__sesiones_max: int = sesiones_max
        self.__sesiones_usadas: int = 0

        GestorLog.info(
            f"Servicio creado: AsesoriaEspecializada '{nombre}' | "
            f"área={area} | nivel={nivel.value} | asesor={asesor}",
            modulo="Servicio"
        )

    @property
    def area(self) -> str:
        return self.__area

    @property
    def nivel(self) -> NivelAsesoria:
        return self.__nivel

    @property
    def asesor(self) -> str:
        return self.__asesor

    @property
    def sesiones_disponibles(self) -> int:
        return self.__sesiones_max - self.__sesiones_usadas

    @property
    def multiplicador_nivel(self) -> float:
        return self._MULTIPLICADORES[self.__nivel]

    def usar_sesion(self) -> None:
        """Consume una sesión disponible."""
        if self.__sesiones_usadas >= self.__sesiones_max:
            raise ServicioNoDisponibleError(
                self._nombre, "se alcanzó el máximo de sesiones"
            )
        self.__sesiones_usadas += 1

    # ── Polimorfismo ─────────────────────────────────────────────────────────

    def calcular_costo(self, duracion_horas: float) -> float:
        """
        Costo = precio_hora × duración × multiplicador_nivel.
        El multiplicador varía según la complejidad de la asesoría.
        """
        self.validar_parametros(duracion_horas)
        duracion_horas = float(duracion_horas)
        multiplicador = self._MULTIPLICADORES[self.__nivel]
        costo = self._precio_hora * duracion_horas * multiplicador
        return round(costo, 2)

    def describir(self) -> str:
        mult = self._MULTIPLICADORES[self.__nivel]
        return (
            f"═══ ASESORÍA ESPECIALIZADA ═══\n"
            f"  Nombre           : {self._nombre}\n"
            f"  ID               : {self.id}\n"
            f"  Área             : {self.__area}\n"
            f"  Nivel            : {self.__nivel.value} (×{mult:.2f})\n"
            f"  Asesor           : {self.__asesor}\n"
            f"  Precio base/hora : ${self._precio_hora:,.2f}\n"
            f"  Precio real/hora : ${self._precio_hora * mult:,.2f}\n"
            f"  Sesiones máx.    : {self.__sesiones_max}\n"
            f"  Sesiones disp.   : {self.sesiones_disponibles}\n"
            f"  Estado           : {self._estado.value}"
        )

    def validar_parametros(self, duracion_horas: float, **kwargs) -> None:
        """Valida duración y sesiones disponibles."""
        try:
            duracion_horas = float(duracion_horas)
        except (TypeError, ValueError):
            raise ParametroServicioInvalidoError(
                "duracion_horas", duracion_horas, "debe ser numérico"
            )

        if not (self._DURACION_MINIMA <= duracion_horas <= self._DURACION_MAXIMA):
            raise ParametroServicioInvalidoError(
                "duracion_horas", duracion_horas,
                f"entre {self._DURACION_MINIMA}h y {self._DURACION_MAXIMA}h"
            )

        sesiones = kwargs.get("sesiones", 1)
        try:
            sesiones = int(sesiones)
        except (TypeError, ValueError):
            raise ParametroServicioInvalidoError("sesiones", sesiones, "debe ser entero")

        if sesiones < 1:
            raise ParametroServicioInvalidoError(
                "sesiones", sesiones, "debe ser al menos 1"
            )
        if sesiones > self.sesiones_disponibles:
            raise CapacidadExcedidaError(
                self._nombre, self.sesiones_disponibles, sesiones
            )

    def a_diccionario(self) -> dict:
        base = super().a_diccionario()
        base.update({
            "area": self.__area,
            "nivel": self.__nivel.value,
            "asesor": self.__asesor,
            "sesiones_max": self.__sesiones_max,
            "sesiones_disponibles": self.sesiones_disponibles,
            "multiplicador": self._MULTIPLICADORES[self.__nivel],
        })
        return base


# ─────────────────────────────────────────────────────────────────────────────
# REPOSITORIO DE SERVICIOS
# ─────────────────────────────────────────────────────────────────────────────

class RepositorioServicios:
    """Almacén en memoria de todos los servicios del sistema."""

    def __init__(self):
        self.__servicios: dict[str, Servicio] = {}

    def registrar(self, servicio: Servicio) -> None:
        """Agrega un servicio al repositorio."""
        from excepciones import ServicioError
        if servicio.id in self.__servicios:
            raise ServicioError(
                f"Ya existe un servicio con ID '{servicio.id}'.",
                "SRV-006"
            )
        self.__servicios[servicio.id] = servicio
        GestorLog.debug(
            f"Servicio almacenado: {servicio.nombre} | ID={servicio.id}",
            modulo="RepositorioServicios"
        )

    def obtener(self, id_servicio: str) -> Servicio:
        """
        Recupera un servicio por su ID.

        Raises:
            ServicioNoEncontradoError: si no existe.
        """
        from excepciones import ServicioNoEncontradoError
        try:
            return self.__servicios[id_servicio]
        except KeyError:
            raise ServicioNoEncontradoError(id_servicio)

    def listar(
        self,
        solo_disponibles: bool = False,
        tipo: Optional[type] = None,
    ) -> list[Servicio]:
        """Devuelve lista de servicios con filtros opcionales."""
        servicios = list(self.__servicios.values())
        if solo_disponibles:
            servicios = [s for s in servicios if s.disponible]
        if tipo:
            servicios = [s for s in servicios if isinstance(s, tipo)]
        return servicios

    @property
    def total(self) -> int:
        return len(self.__servicios)