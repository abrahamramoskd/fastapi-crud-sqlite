# 🚀 REST API CRUD — FastAPI + SQLite + JWT

API RESTful completa con autenticación JWT, CRUD de Productos y Tareas.
Desarrollada con **FastAPI**, **SQLAlchemy** y **SQLite**. Lista para conectar a cualquier frontend.

---

## ✨ Características

- 🔐 **Autenticación JWT** — Registro, login y protección de rutas con tokens Bearer
- 🔒 **Hash de contraseñas** con bcrypt (nunca se guardan en texto plano)
- 📦 **CRUD de Productos** — Crear, listar, actualizar y eliminar (soft delete)
- ✅ **CRUD de Tareas** — Por usuario autenticado, con filtros y toggle de completado
- 📄 **Documentación automática** — Swagger UI y ReDoc generados por FastAPI
- 🗃️ **SQLite** — Base de datos embebida, sin configurar ningún servidor
- 🌐 **CORS** configurado para conectar con cualquier frontend
- 📏 **Paginación** y filtros en los endpoints de listado

---

## 🛠️ Stack

| Tecnología | Uso |
|---|---|
| **FastAPI** | Framework web principal |
| **SQLAlchemy** | ORM — mapeo de tablas a clases Python |
| **SQLite** | Base de datos embebida |
| **Pydantic** | Validación y serialización de datos |
| **python-jose** | Generación y verificación de JWT |
| **passlib / bcrypt** | Hash seguro de contraseñas |
| **Uvicorn** | Servidor ASGI |

---

## 🚀 Instalación y ejecución

```bash
# 1. Clonar el repositorio
git clone https://github.com/abrahamramoskd/fastapi-crud-sqlite.git
cd fastapi-crud-sqlite

# 2. Instalar dependencias
pip install -r requirements.txt

# 3. Ejecutar el servidor
uvicorn main:app --reload
```

El servidor arranca en `http://127.0.0.1:8000`

---

## 📖 Documentación interactiva

| URL | Descripción |
|---|---|
| `http://127.0.0.1:8000/docs` | **Swagger UI** — prueba los endpoints directamente |
| `http://127.0.0.1:8000/redoc` | **ReDoc** — documentación elegante |

> En Swagger UI usa el botón **Authorize 🔒** para autenticarte con tu token JWT.

---

## 📡 Endpoints

### 🔐 Autenticación
| Método | Ruta | Descripción | Auth |
|---|---|---|---|
| `POST` | `/auth/register` | Registrar usuario | ❌ |
| `POST` | `/auth/login` | Login → devuelve token JWT | ❌ |
| `GET` | `/auth/me` | Perfil del usuario actual | ✅ |

### 📦 Productos
| Método | Ruta | Descripción | Auth |
|---|---|---|---|
| `GET` | `/productos` | Listar productos (paginado, filtro categoría) | ❌ |
| `POST` | `/productos` | Crear producto | ✅ |
| `GET` | `/productos/{id}` | Obtener producto por ID | ❌ |
| `PUT` | `/productos/{id}` | Actualizar producto | ✅ |
| `DELETE` | `/productos/{id}` | Eliminar producto (soft delete) | ✅ |

### ✅ Tareas
| Método | Ruta | Descripción | Auth |
|---|---|---|---|
| `GET` | `/tareas` | Mis tareas (filtro completada/prioridad) | ✅ |
| `POST` | `/tareas` | Crear tarea | ✅ |
| `GET` | `/tareas/{id}` | Obtener tarea | ✅ |
| `PUT` | `/tareas/{id}` | Actualizar tarea | ✅ |
| `PATCH` | `/tareas/{id}/completar` | Toggle completada ↔ pendiente | ✅ |
| `DELETE` | `/tareas/{id}` | Eliminar tarea | ✅ |

---

## 🧪 Ejemplo de uso

```bash
# 1. Registrar usuario
curl -X POST http://localhost:8000/auth/register \
  -H "Content-Type: application/json" \
  -d '{"nombre": "Abraham", "email": "abraham@email.com", "password": "123456"}'

# 2. Login → obtener token
curl -X POST http://localhost:8000/auth/login \
  -F "username=abraham@email.com" \
  -F "password=123456"

# 3. Crear tarea (con token)
curl -X POST http://localhost:8000/tareas \
  -H "Authorization: Bearer TU_TOKEN_AQUI" \
  -H "Content-Type: application/json" \
  -d '{"titulo": "Subir portafolio", "prioridad": "alta"}'
```

---

## 🗂️ Estructura del proyecto

```
fastapi-crud-sqlite/
├── main.py           # Toda la aplicación (modelos, rutas, esquemas)
├── requirements.txt  # Dependencias
├── api_db.sqlite3    # Base de datos (se crea automáticamente)
└── README.md
```

---

## 👤 Autor

**Abraham Ramos** — [@abrahamramoskd](https://github.com/abrahamramoskd)

Ing. Entornos Virtuales & Negocios Digitales | Dev Full Stack · Founder @IvalityEstudios

---

## 📄 Licencia

MIT — úsalo, modifícalo y compártelo libremente.
