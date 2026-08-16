from pydantic import BaseModel, ConfigDict, PositiveInt


class CategoriaDTO(BaseModel):
    id: int
    nombre: str
    model_config = ConfigDict(from_attributes=True)


class ProductoDTO(BaseModel):
    id: int
    nombre: str
    precio_garzon: PositiveInt
    precio_cliente: PositiveInt
    imagen_producto: str | None = None
    categoria: CategoriaDTO

    model_config = ConfigDict(from_attributes=True)
