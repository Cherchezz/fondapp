from pydantic import BaseModel, ConfigDict


class GarzonDTO(BaseModel):
    id: int
    nombre: str
    apellido: str
    rut: str
    activo: bool

    model_config = ConfigDict(from_attributes=True)


class GarzonCreateDTO(BaseModel):
    nombre: str
    apellido: str
    rut: str
    activo: bool = True


class GarzonUpdateDTO(BaseModel):
    nombre: str | None = None
    apellido: str | None = None
    rut: str | None = None
    activo: bool | None = None

