from pydantic import BaseModel, ConfigDict


class CajaDTO(BaseModel):
    id: int
    id_machine: str | None = None
    activo: bool = True

    model_config = ConfigDict(from_attributes=True)


class CajaCreateDTO(BaseModel):
    id: int | None = None
    id_machine: str | None = None
    activo: bool = True


class CajaUpdateDTO(BaseModel):
    id_machine: str | None = None
    activo: bool | None = None
