from pydantic import BaseModel, ConfigDict


class GarzonDTO(BaseModel):
    id: int
    nombre: str
    apellido: str
    rut: str
    activo: bool

    model_config = ConfigDict(from_attributes=True)
