from pydantic import BaseModel, ConfigDict, PositiveInt


class CategoriaDTO(BaseModel):
    id: int
    nombre: str
    model_config = ConfigDict(from_attributes=True)


class CategoriaCreateDTO(BaseModel):
    nombre: str


class CategoriaUpdateDTO(BaseModel):
    nombre: str | None = None



class ProductoDTO(BaseModel):
    id: int
    nombre: str
    precio_garzon: PositiveInt
    precio_cliente: PositiveInt
    imagen_producto: str | None = None
    activo: bool = True
    categoria: CategoriaDTO

    model_config = ConfigDict(from_attributes=True)


class ProductoCreateDTO(BaseModel):
    nombre: str
    precio_garzon: PositiveInt
    precio_cliente: PositiveInt
    categoria_id: int
    imagen_producto: str | None = None
    activo: bool = True


class ProductoUpdateDTO(BaseModel):
    nombre: str | None = None
    precio_garzon: PositiveInt | None = None
    precio_cliente: PositiveInt | None = None
    categoria_id: int | None = None
    imagen_producto: str | None = None
    activo: bool | None = None

