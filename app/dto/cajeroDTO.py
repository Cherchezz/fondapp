from pydantic import BaseModel, ConfigDict


class CajeroDTO(BaseModel):
    id: int
    nombre: str
    apellido: str
    rut: str

    model_config = ConfigDict(from_attributes=True)
