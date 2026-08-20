from pydantic import BaseModel, ConfigDict


class CajeroDTO(BaseModel):
    id: int
    nombre: str
    apellido: str
    rut: str

    model_config = ConfigDict(from_attributes=True)


class CajeroCreateDTO(BaseModel):
    nombre: str
    apellido: str
    rut: str


class CajeroUpdateDTO(BaseModel):
    nombre: str | None = None
    apellido: str | None = None
    rut: str | None = None

