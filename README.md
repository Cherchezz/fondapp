
#FondaAPP


## base de datos con docker

el archivo compose.yml tiene la especificacion  de la base de datos de postgresql, por lo cual se debe de tener intalado docker 

```bash
docker compose up -d
```

## se utiliza el gestor de dependencia UV 

```bash
#comando para descargar y intalar las dependencias
uv sync
```


## alembic es la herramienta para gestionar migraciones de base de datos de sqlalchemy


```bash 
#Comando para generar las migraciones de los modelos 
uv run alembic revision autogenerate -m "mensaje"

#Comando para llevar a cabo la migracion.
uv run alembic upgrade head 

#Comando  muestra la migracion aplicada en base de datos
uv run alembic current 

#comando muestra la ultima migracion en el codigo del proyecto
uv run alemebic heads 
```


## para iniciar la aplicacion
```bash
uv run main.py
```
