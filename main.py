"""
╔══════════════════════════════════════════════════════════════════════════╗
║               REST API CRUD — FastAPI + SQLite + JWT                    ║
║                     Abraham Ramos — Full Stack                          ║
╚══════════════════════════════════════════════════════════════════════════╝

DESCRIPCIÓN:
    API RESTful completa con autenticación JWT, CRUD de Productos y Tareas.
    Lista para conectar a cualquier frontend (ventapro, React, Vue, etc.)

INSTALACIÓN:
    pip install fastapi uvicorn sqlalchemy passlib[bcrypt] python-jose[cryptography] python-multipart

EJECUCIÓN:
    uvicorn main:app --reload

DOCUMENTACIÓN AUTOMÁTICA:
    http://127.0.0.1:8000/docs        ← Swagger UI interactivo
    http://127.0.0.1:8000/redoc       ← ReDoc

ENDPOINTS:
    POST   /auth/register             Registrar usuario
    POST   /auth/login                Login → devuelve token JWT

    GET    /productos                 Listar todos los productos
    POST   /productos                 Crear producto
    GET    /productos/{id}            Obtener producto por ID
    PUT    /productos/{id}            Actualizar producto
    DELETE /productos/{id}            Eliminar producto

    GET    /tareas                    Listar tareas del usuario autenticado
    POST   /tareas                    Crear tarea
    GET    /tareas/{id}               Obtener tarea
    PUT    /tareas/{id}               Actualizar tarea
    DELETE /tareas/{id}               Eliminar tarea
    PATCH  /tareas/{id}/completar     Marcar tarea como completada
"""

# ── Librerías estándar ──────────────────────────────────────────────────────
from datetime import datetime, timedelta
from typing import List, Optional

# ── FastAPI ─────────────────────────────────────────────────────────────────
from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from fastapi.middleware.cors import CORSMiddleware

# ── Base de datos (SQLAlchemy ORM + SQLite) ─────────────────────────────────
from sqlalchemy import (
    create_engine, Column, Integer, String,
    Float, Boolean, DateTime, ForeignKey, Text
)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session, relationship

# ── Esquemas de datos (Pydantic) ─────────────────────────────────────────────
from pydantic import BaseModel, EmailStr, Field

# ── Seguridad: hashing de contraseñas y JWT ──────────────────────────────────
from passlib.context import CryptContext
from jose import JWTError, jwt


# ╔══════════════════════════════════════════════════════════════════════════╗
# ║  CONFIGURACIÓN GLOBAL                                                   ║
# ╚══════════════════════════════════════════════════════════════════════════╝

# ── JWT ──────────────────────────────────────────────────────────────────────
# IMPORTANTE: en producción cambia SECRET_KEY por una cadena aleatoria larga.
# Puedes generar una con: python -c "import secrets; print(secrets.token_hex(32))"
SECRET_KEY  = "cambia-esto-por-una-clave-secreta-muy-larga-en-produccion"
ALGORITHM   = "HS256"
TOKEN_EXPIRE_MINUTES = 60 * 24   # El token dura 24 horas

# ── Hash de contraseñas (bcrypt es el estándar de la industria) ──────────────
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# ── OAuth2: el token viaja en el header Authorization: Bearer <token> ────────
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")


# ╔══════════════════════════════════════════════════════════════════════════╗
# ║  BASE DE DATOS — SQLAlchemy + SQLite                                    ║
# ║                                                                         ║
# ║  SQLite guarda todo en un archivo local (api_db.sqlite3).               ║
# ║  No requiere instalar ningún servidor de base de datos.                 ║
# ╚══════════════════════════════════════════════════════════════════════════╝

# URL de conexión: "sqlite:///./nombre_archivo.sqlite3"
DATABASE_URL = "sqlite:///./api_db.sqlite3"

# check_same_thread=False es necesario para que SQLite funcione con FastAPI
engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False}
)

# SessionLocal: fábrica de sesiones de base de datos
# autocommit=False → los cambios se confirman manualmente con db.commit()
# autoflush=False  → evita escrituras automáticas intermedias
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Base declarativa: todas las tablas heredan de aquí
Base = declarative_base()


# ╔══════════════════════════════════════════════════════════════════════════╗
# ║  MODELOS DE BASE DE DATOS (Tablas SQLite)                               ║
# ╚══════════════════════════════════════════════════════════════════════════╝

class UsuarioDB(Base):
    """
    Tabla 'usuarios' — almacena credenciales y datos del usuario.
    La contraseña NUNCA se guarda en texto plano, solo el hash bcrypt.
    """
    __tablename__ = "usuarios"

    id         = Column(Integer, primary_key=True, index=True)
    nombre     = Column(String(100), nullable=False)
    email      = Column(String(150), unique=True, index=True, nullable=False)
    password   = Column(String(255), nullable=False)   # Hash bcrypt
    activo     = Column(Boolean, default=True)
    creado_en  = Column(DateTime, default=datetime.utcnow)

    # Relaciones: un usuario tiene muchas tareas
    tareas     = relationship("TareaDB", back_populates="usuario",
                               cascade="all, delete-orphan")


class ProductoDB(Base):
    """
    Tabla 'productos' — catálogo general (no ligado a usuario).
    Útil para inventario, tienda, etc.
    """
    __tablename__ = "productos"

    id          = Column(Integer, primary_key=True, index=True)
    nombre      = Column(String(200), nullable=False, index=True)
    descripcion = Column(Text, nullable=True)
    precio      = Column(Float, nullable=False)
    stock       = Column(Integer, default=0)
    categoria   = Column(String(100), nullable=True)
    activo      = Column(Boolean, default=True)
    creado_en   = Column(DateTime, default=datetime.utcnow)
    actualizado = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class TareaDB(Base):
    """
    Tabla 'tareas' — lista de tareas por usuario.
    Cada tarea pertenece a un usuario (ForeignKey).
    """
    __tablename__ = "tareas"

    id           = Column(Integer, primary_key=True, index=True)
    titulo       = Column(String(200), nullable=False)
    descripcion  = Column(Text, nullable=True)
    completada   = Column(Boolean, default=False)
    prioridad    = Column(String(10), default="media")  # baja | media | alta
    fecha_limite = Column(DateTime, nullable=True)
    creado_en    = Column(DateTime, default=datetime.utcnow)

    # Llave foránea: referencia al usuario propietario
    usuario_id   = Column(Integer, ForeignKey("usuarios.id"), nullable=False)
    usuario      = relationship("UsuarioDB", back_populates="tareas")


# Crear todas las tablas en SQLite si no existen
Base.metadata.create_all(bind=engine)


# ╔══════════════════════════════════════════════════════════════════════════╗
# ║  SCHEMAS PYDANTIC — Validación y serialización de datos                 ║
# ║                                                                         ║
# ║  Pydantic valida automáticamente los tipos y formatos de los datos      ║
# ║  que entran (request body) y salen (response) de la API.               ║
# ╚══════════════════════════════════════════════════════════════════════════╝

# ── Autenticación ─────────────────────────────────────────────────────────────

class UsuarioRegistro(BaseModel):
    """Datos necesarios para registrar un nuevo usuario."""
    nombre:   str = Field(..., min_length=2, max_length=100, example="Abraham Ramos")
    email:    str = Field(..., example="abraham@email.com")
    password: str = Field(..., min_length=6, example="mipassword123")

class UsuarioResponse(BaseModel):
    """Datos que se devuelven al consultar un usuario (sin contraseña)."""
    id:        int
    nombre:    str
    email:     str
    activo:    bool
    creado_en: datetime

    class Config:
        from_attributes = True   # Permite convertir objetos SQLAlchemy a Pydantic

class Token(BaseModel):
    """Respuesta del endpoint de login."""
    access_token: str
    token_type:   str = "bearer"
    usuario:      UsuarioResponse


# ── Productos ─────────────────────────────────────────────────────────────────

class ProductoCreate(BaseModel):
    """Datos para crear o actualizar un producto."""
    nombre:      str   = Field(..., min_length=2, example="Laptop HP")
    descripcion: Optional[str] = Field(None, example="Laptop 15 pulgadas, 16GB RAM")
    precio:      float = Field(..., gt=0, example=12999.99)
    stock:       int   = Field(0, ge=0, example=10)
    categoria:   Optional[str] = Field(None, example="Electrónica")

class ProductoUpdate(BaseModel):
    """Todos los campos son opcionales en la actualización (PATCH-style PUT)."""
    nombre:      Optional[str]   = None
    descripcion: Optional[str]   = None
    precio:      Optional[float] = Field(None, gt=0)
    stock:       Optional[int]   = Field(None, ge=0)
    categoria:   Optional[str]   = None
    activo:      Optional[bool]  = None

class ProductoResponse(BaseModel):
    id:          int
    nombre:      str
    descripcion: Optional[str]
    precio:      float
    stock:       int
    categoria:   Optional[str]
    activo:      bool
    creado_en:   datetime

    class Config:
        from_attributes = True


# ── Tareas ────────────────────────────────────────────────────────────────────

class TareaCreate(BaseModel):
    titulo:       str = Field(..., min_length=2, example="Terminar el portafolio")
    descripcion:  Optional[str] = Field(None, example="Subir todos los proyectos a GitHub")
    prioridad:    str = Field("media", pattern="^(baja|media|alta)$")
    fecha_limite: Optional[datetime] = None

class TareaUpdate(BaseModel):
    titulo:       Optional[str]      = None
    descripcion:  Optional[str]      = None
    prioridad:    Optional[str]      = Field(None, pattern="^(baja|media|alta)$")
    fecha_limite: Optional[datetime] = None
    completada:   Optional[bool]     = None

class TareaResponse(BaseModel):
    id:           int
    titulo:       str
    descripcion:  Optional[str]
    completada:   bool
    prioridad:    str
    fecha_limite: Optional[datetime]
    creado_en:    datetime
    usuario_id:   int

    class Config:
        from_attributes = True


# ╔══════════════════════════════════════════════════════════════════════════╗
# ║  UTILIDADES                                                             ║
# ╚══════════════════════════════════════════════════════════════════════════╝

def get_db():
    """
    Dependencia que provee una sesión de base de datos por request.
    El bloque 'finally' garantiza que la sesión se cierre aunque haya error.
    FastAPI inyecta esto automáticamente con Depends(get_db).
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def hash_password(password: str) -> str:
    """Convierte una contraseña en texto plano a su hash bcrypt."""
    return pwd_context.hash(password)


def verify_password(plain: str, hashed: str) -> bool:
    """Verifica que una contraseña en texto plano coincida con su hash."""
    return pwd_context.verify(plain, hashed)


def create_jwt_token(data: dict) -> str:
    """
    Genera un token JWT firmado con SECRET_KEY.
    'data' contiene el payload (ej: {"sub": "email@ejemplo.com"}).
    Se agrega la fecha de expiración automáticamente.
    """
    payload = data.copy()
    expira  = datetime.utcnow() + timedelta(minutes=TOKEN_EXPIRE_MINUTES)
    payload.update({"exp": expira})
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def get_current_user(
    token: str = Depends(oauth2_scheme),
    db:    Session = Depends(get_db)
) -> UsuarioDB:
    """
    Dependencia de autenticación:
      1. Decodifica el token JWT.
      2. Extrae el email del payload ("sub").
      3. Busca el usuario en la base de datos.
      4. Lanza 401 si el token es inválido o el usuario no existe.

    Se usa con Depends(get_current_user) en cualquier endpoint protegido.
    """
    credentials_error = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Token inválido o expirado",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        email: str = payload.get("sub")
        if not email:
            raise credentials_error
    except JWTError:
        raise credentials_error

    usuario = db.query(UsuarioDB).filter(UsuarioDB.email == email).first()
    if not usuario or not usuario.activo:
        raise credentials_error
    return usuario


# ╔══════════════════════════════════════════════════════════════════════════╗
# ║  APLICACIÓN FASTAPI                                                     ║
# ╚══════════════════════════════════════════════════════════════════════════╝

app = FastAPI(
    title       = "API CRUD — Abraham Ramos",
    description = "REST API con autenticación JWT, CRUD de Productos y Tareas. "
                  "Desarrollada con FastAPI + SQLite.",
    version     = "1.0.0",
    contact     = {
        "name":  "Abraham Ramos",
        "url":   "https://github.com/abrahamramoskd",
    },
)

# ── CORS: permite que el frontend haga peticiones a esta API ─────────────────
# En producción reemplaza ["*"] por la URL real de tu frontend.
app.add_middleware(
    CORSMiddleware,
    allow_origins     = ["*"],   # ej: ["https://tudominio.com"]
    allow_credentials = True,
    allow_methods     = ["*"],
    allow_headers     = ["*"],
)


# ╔══════════════════════════════════════════════════════════════════════════╗
# ║  RUTAS — AUTENTICACIÓN (/auth)                                          ║
# ╚══════════════════════════════════════════════════════════════════════════╝

@app.post(
    "/auth/register",
    response_model = UsuarioResponse,
    status_code    = status.HTTP_201_CREATED,
    tags           = ["Autenticación"],
    summary        = "Registrar nuevo usuario"
)
def register(datos: UsuarioRegistro, db: Session = Depends(get_db)):
    """
    Registra un nuevo usuario en la base de datos.
    - Verifica que el email no esté ya registrado.
    - Hashea la contraseña antes de guardarla.
    """
    # Verificar si el email ya existe
    existe = db.query(UsuarioDB).filter(UsuarioDB.email == datos.email).first()
    if existe:
        raise HTTPException(
            status_code = status.HTTP_400_BAD_REQUEST,
            detail      = "El email ya está registrado"
        )

    # Crear usuario con contraseña hasheada
    nuevo = UsuarioDB(
        nombre   = datos.nombre,
        email    = datos.email,
        password = hash_password(datos.password)
    )
    db.add(nuevo)
    db.commit()
    db.refresh(nuevo)   # Recarga el objeto para obtener el ID generado
    return nuevo


@app.post(
    "/auth/login",
    response_model = Token,
    tags           = ["Autenticación"],
    summary        = "Iniciar sesión — devuelve token JWT"
)
def login(
    form: OAuth2PasswordRequestForm = Depends(),
    db:   Session = Depends(get_db)
):
    """
    Login con email (username) y contraseña.
    Devuelve un token JWT para usar en endpoints protegidos.

    En Swagger UI usa el botón 'Authorize 🔒' para autenticarte.
    """
    # Buscar usuario por email
    usuario = db.query(UsuarioDB).filter(UsuarioDB.email == form.username).first()

    # Verificar usuario y contraseña
    if not usuario or not verify_password(form.password, usuario.password):
        raise HTTPException(
            status_code = status.HTTP_401_UNAUTHORIZED,
            detail      = "Email o contraseña incorrectos",
            headers     = {"WWW-Authenticate": "Bearer"},
        )

    if not usuario.activo:
        raise HTTPException(
            status_code = status.HTTP_403_FORBIDDEN,
            detail      = "Usuario inactivo"
        )

    # Generar token JWT con el email como identificador
    token = create_jwt_token({"sub": usuario.email})
    return {"access_token": token, "token_type": "bearer", "usuario": usuario}


@app.get(
    "/auth/me",
    response_model = UsuarioResponse,
    tags           = ["Autenticación"],
    summary        = "Obtener perfil del usuario autenticado"
)
def get_me(current_user: UsuarioDB = Depends(get_current_user)):
    """Devuelve los datos del usuario autenticado (requiere token)."""
    return current_user


# ╔══════════════════════════════════════════════════════════════════════════╗
# ║  RUTAS — PRODUCTOS (/productos)                                         ║
# ║  Públicas para lectura, protegidas para escritura.                      ║
# ╚══════════════════════════════════════════════════════════════════════════╝

@app.get(
    "/productos",
    response_model = List[ProductoResponse],
    tags           = ["Productos"],
    summary        = "Listar todos los productos"
)
def listar_productos(
    skip:      int = 0,
    limit:     int = 20,
    categoria: Optional[str] = None,
    db:        Session = Depends(get_db)
):
    """
    Devuelve la lista de productos activos.
    - skip/limit: paginación (ej: ?skip=0&limit=10)
    - categoria:  filtrar por categoría (ej: ?categoria=Electrónica)
    """
    query = db.query(ProductoDB).filter(ProductoDB.activo == True)
    if categoria:
        query = query.filter(ProductoDB.categoria == categoria)
    return query.offset(skip).limit(limit).all()


@app.post(
    "/productos",
    response_model = ProductoResponse,
    status_code    = status.HTTP_201_CREATED,
    tags           = ["Productos"],
    summary        = "Crear nuevo producto (requiere autenticación)"
)
def crear_producto(
    datos:        ProductoCreate,
    db:           Session = Depends(get_db),
    _:            UsuarioDB = Depends(get_current_user)   # Solo usuarios autenticados
):
    """Crea un nuevo producto. Requiere token JWT."""
    producto = ProductoDB(**datos.model_dump())
    db.add(producto)
    db.commit()
    db.refresh(producto)
    return producto


@app.get(
    "/productos/{producto_id}",
    response_model = ProductoResponse,
    tags           = ["Productos"],
    summary        = "Obtener producto por ID"
)
def obtener_producto(producto_id: int, db: Session = Depends(get_db)):
    """Devuelve un producto específico por su ID."""
    producto = db.query(ProductoDB).filter(ProductoDB.id == producto_id).first()
    if not producto:
        raise HTTPException(
            status_code = status.HTTP_404_NOT_FOUND,
            detail      = f"Producto con ID {producto_id} no encontrado"
        )
    return producto


@app.put(
    "/productos/{producto_id}",
    response_model = ProductoResponse,
    tags           = ["Productos"],
    summary        = "Actualizar producto (requiere autenticación)"
)
def actualizar_producto(
    producto_id: int,
    datos:       ProductoUpdate,
    db:          Session = Depends(get_db),
    _:           UsuarioDB = Depends(get_current_user)
):
    """
    Actualiza los campos enviados de un producto.
    Solo se modifican los campos que se incluyen en el body.
    """
    producto = db.query(ProductoDB).filter(ProductoDB.id == producto_id).first()
    if not producto:
        raise HTTPException(status_code=404, detail="Producto no encontrado")

    # model_dump(exclude_unset=True) → solo los campos enviados en el body
    for campo, valor in datos.model_dump(exclude_unset=True).items():
        setattr(producto, campo, valor)

    producto.actualizado = datetime.utcnow()
    db.commit()
    db.refresh(producto)
    return producto


@app.delete(
    "/productos/{producto_id}",
    status_code = status.HTTP_204_NO_CONTENT,
    tags        = ["Productos"],
    summary     = "Eliminar producto (requiere autenticación)"
)
def eliminar_producto(
    producto_id: int,
    db:          Session = Depends(get_db),
    _:           UsuarioDB = Depends(get_current_user)
):
    """
    Soft delete: marca el producto como inactivo en lugar de borrarlo.
    Así se conserva el historial de datos.
    """
    producto = db.query(ProductoDB).filter(ProductoDB.id == producto_id).first()
    if not producto:
        raise HTTPException(status_code=404, detail="Producto no encontrado")

    producto.activo = False   # Soft delete (no se borra de la BD)
    db.commit()


# ╔══════════════════════════════════════════════════════════════════════════╗
# ║  RUTAS — TAREAS (/tareas)                                               ║
# ║  Todas protegidas: cada usuario solo ve sus propias tareas.             ║
# ╚══════════════════════════════════════════════════════════════════════════╝

@app.get(
    "/tareas",
    response_model = List[TareaResponse],
    tags           = ["Tareas"],
    summary        = "Listar mis tareas"
)
def listar_tareas(
    completada: Optional[bool] = None,
    prioridad:  Optional[str]  = None,
    skip:       int = 0,
    limit:      int = 50,
    db:         Session  = Depends(get_db),
    usuario:    UsuarioDB = Depends(get_current_user)
):
    """
    Lista las tareas del usuario autenticado.
    Filtros opcionales: ?completada=false&prioridad=alta
    """
    query = db.query(TareaDB).filter(TareaDB.usuario_id == usuario.id)
    if completada is not None:
        query = query.filter(TareaDB.completada == completada)
    if prioridad:
        query = query.filter(TareaDB.prioridad == prioridad)
    return query.order_by(TareaDB.creado_en.desc()).offset(skip).limit(limit).all()


@app.post(
    "/tareas",
    response_model = TareaResponse,
    status_code    = status.HTTP_201_CREATED,
    tags           = ["Tareas"],
    summary        = "Crear nueva tarea"
)
def crear_tarea(
    datos:   TareaCreate,
    db:      Session  = Depends(get_db),
    usuario: UsuarioDB = Depends(get_current_user)
):
    """Crea una tarea asociada al usuario autenticado."""
    tarea = TareaDB(**datos.model_dump(), usuario_id=usuario.id)
    db.add(tarea)
    db.commit()
    db.refresh(tarea)
    return tarea


@app.get(
    "/tareas/{tarea_id}",
    response_model = TareaResponse,
    tags           = ["Tareas"],
    summary        = "Obtener tarea por ID"
)
def obtener_tarea(
    tarea_id: int,
    db:       Session  = Depends(get_db),
    usuario:  UsuarioDB = Depends(get_current_user)
):
    """Devuelve una tarea específica. Solo si pertenece al usuario autenticado."""
    tarea = db.query(TareaDB).filter(
        TareaDB.id == tarea_id,
        TareaDB.usuario_id == usuario.id
    ).first()
    if not tarea:
        raise HTTPException(status_code=404, detail="Tarea no encontrada")
    return tarea


@app.put(
    "/tareas/{tarea_id}",
    response_model = TareaResponse,
    tags           = ["Tareas"],
    summary        = "Actualizar tarea"
)
def actualizar_tarea(
    tarea_id: int,
    datos:    TareaUpdate,
    db:       Session  = Depends(get_db),
    usuario:  UsuarioDB = Depends(get_current_user)
):
    """Actualiza los campos enviados de una tarea del usuario autenticado."""
    tarea = db.query(TareaDB).filter(
        TareaDB.id == tarea_id,
        TareaDB.usuario_id == usuario.id
    ).first()
    if not tarea:
        raise HTTPException(status_code=404, detail="Tarea no encontrada")

    for campo, valor in datos.model_dump(exclude_unset=True).items():
        setattr(tarea, campo, valor)

    db.commit()
    db.refresh(tarea)
    return tarea


@app.patch(
    "/tareas/{tarea_id}/completar",
    response_model = TareaResponse,
    tags           = ["Tareas"],
    summary        = "Marcar tarea como completada / pendiente"
)
def completar_tarea(
    tarea_id: int,
    db:       Session  = Depends(get_db),
    usuario:  UsuarioDB = Depends(get_current_user)
):
    """Alterna el estado completada ↔ pendiente de una tarea."""
    tarea = db.query(TareaDB).filter(
        TareaDB.id == tarea_id,
        TareaDB.usuario_id == usuario.id
    ).first()
    if not tarea:
        raise HTTPException(status_code=404, detail="Tarea no encontrada")

    tarea.completada = not tarea.completada   # Toggle
    db.commit()
    db.refresh(tarea)
    return tarea


@app.delete(
    "/tareas/{tarea_id}",
    status_code = status.HTTP_204_NO_CONTENT,
    tags        = ["Tareas"],
    summary     = "Eliminar tarea"
)
def eliminar_tarea(
    tarea_id: int,
    db:       Session  = Depends(get_db),
    usuario:  UsuarioDB = Depends(get_current_user)
):
    """Elimina permanentemente una tarea del usuario autenticado."""
    tarea = db.query(TareaDB).filter(
        TareaDB.id == tarea_id,
        TareaDB.usuario_id == usuario.id
    ).first()
    if not tarea:
        raise HTTPException(status_code=404, detail="Tarea no encontrada")

    db.delete(tarea)
    db.commit()


# ╔══════════════════════════════════════════════════════════════════════════╗
# ║  RUTA RAÍZ — Health Check                                               ║
# ╚══════════════════════════════════════════════════════════════════════════╝

@app.get("/", tags=["General"], summary="Health check")
def root():
    """Verifica que la API esté corriendo correctamente."""
    return {
        "mensaje":    "API funcionando correctamente ✅",
        "version":    "1.0.0",
        "docs":       "/docs",
        "autor":      "Abraham Ramos",
        "github":     "https://github.com/abrahamramoskd",
    }
