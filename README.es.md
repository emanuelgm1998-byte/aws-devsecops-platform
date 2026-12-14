![AWS DevSecOps Platform con el grifo dorado](assets/banner.es.png)

# AWS DevSecOps Platform

**Entrega cada versión con un paquete reproducible y evidencia para auditoría.**

Candidato de ingeniería 1.0.0 · AWS Architecture Series 02/07 · [English](README.md)

Plataforma reutilizable para validar, empaquetar y preparar la entrega de aplicaciones en la cuenta AWS del comprador. Una configuración YAML conecta la CLI Python, GitHub Actions y Terraform. La evaluación local comienza sin credenciales AWS.

**Estado de entrega:** implementación y distribución candidatas con validación local. Workflows alojados, firma y despliegue real requieren aceptación adicional. [Informe de ingeniería](FINAL-ENGINEERING-REPORT.md)

[Arquitectura](#arquitectura) · [Inicio rápido](#inicio-rápido) · [Validación](#seguridad-y-validación) · [Consultas comerciales](#entrega-y-consultas-comerciales)

## Valor para el negocio

Para responsables de ingeniería, equipos de plataforma y consultores que buscan un contrato común entre repositorios, controles y entrega.

| Necesidad | Mecanismo incluido | Utilidad para el equipo |
| --- | --- | --- |
| Incorporar repositorios de forma consistente | CLI, esquema, instaladores y plantillas reutilizables | Aplicar una configuración común a proyectos nuevos o existentes. |
| Revisar evidencia de una versión | Reportes, checksums, SBOM y workflows basados en digest | Inspeccionar los artefactos asociados a una entrega. |
| Controlar cambios de infraestructura | Roles OIDC separados y revisión del plan guardado | Definir quién revisa, publica y despliega. |

El comprador opera el servicio de entrega. La ejecución alojada, la firma sin claves y el despliegue AWS deben integrarse y verificarse en su entorno.

### ¿Puede otro equipo reproducir la entrega?

La prueba genera dos archivos ZIP, compara sus hashes SHA-256 y verifica la CLI extraída. Comprueba que el código incluya ambas fichas comerciales y los archivos de dependencias que usan los flujos. La firma requiere una validación aparte.

**Prueba local** · Python 3.10–3.14 con [requirements.txt](requirements.txt) · [Código](devsecops/packaging.py) · [Pruebas](tests/test_platform.py)

```sh
python -m unittest discover -s tests -p test_platform.py -k distribution -v
```

Para comprobar un ZIP antes de extraerlo, solicita el hash al responsable de la entrega por un canal independiente. Sustituye ambos valores. El hash comprueba la integridad del archivo. La identidad del autor se verifica por separado.

~~~sh
python -m devsecops package --verify RELEASE.zip --expected-sha256 SHA256_HEX
~~~

## Arquitectura

![Workspace local, GitHub Actions y cuenta AWS del comprador](architecture/diagrams/high-level.png)

El workspace valida configuración, ejecuta controles y genera el ZIP. GitHub Actions define CI, seguridad y aprobaciones. En AWS, Bootstrap administra estado y federación OIDC; una raíz independiente administra registro, red, ECS y registros opcionales.

[Diagramas editables](architecture/diagrams/README.md) · [Pipeline](architecture/diagrams/devsecops-pipeline.svg) · [Identidad OIDC](architecture/diagrams/identity-oidc.svg)

## Capacidades y perfiles

- CLI y lanzadores Windows/Linux, esquema estricto e integración de repositorios con vista previa.
- Workflows reutilizables de pruebas, dependencias, secretos, infraestructura y contenedores; políticas OPA en Enterprise.
- Integridad SHA-256 e inventario SPDX; workflows de firma, SBOM y procedencia para futuros digests ECR.
- Roles separados para planificar, desplegar y publicar; entrega mediante aprobación del digest del plan guardado.
- Reportes JSON/HTML, registro de excepciones y procedimientos de recuperación.

| Perfil | Alcance incluido | Uso previsto |
| --- | --- | --- |
| Starter | Instalador, CI, controles de seguridad y reporte JSON | Establecer una base de repositorio sin AWS. |
| Professional | Reporte HTML, entrega Terraform, ECR/ECS opcionales y workflows de firma | Preparar la integración con una cuenta del comprador. |
| Enterprise | OPA obligatorio y configuración por entorno | Aplicar políticas y revisiones de forma consistente. |

Los perfiles empiezan en Development Mode con recursos cloud desactivados. Se admite uso independiente, repositorio existente, infraestructura propia o integración opcional con AWS Secure Cloud Foundation.

[Configuración](docs/CONFIGURATION.md) · [Versiones y hashes](versions.lock) · [Costos](COST-ESTIMATION.md)

## Inicio rápido

Usa Python 3.10–3.14 desde la raíz del repositorio o del ZIP extraído.

**PowerShell**

```powershell
.\scripts\install.ps1
.\.venv\Scripts\python.exe -m devsecops configure --profile professional
.\.venv\Scripts\python.exe -m devsecops validate
```

**Bash**

```bash
bash scripts/install.sh
.venv/bin/python -m devsecops configure --profile professional
.venv/bin/python -m devsecops validate
```

Con el entorno virtual activo, `python -m devsecops install --into PATH --dry-run` permite revisar la incorporación de un repositorio Python/Docker antes de modificarlo.

[Inicio rápido completo](QUICKSTART.md) · [Guía operativa en español](docs/GUIA-OPERATIVA.es.md) · [Despliegue autorizado](docs/DEPLOYMENT.md)

## Seguridad y validación

Development Mode bloquea operaciones AWS. La validación Terraform usa backend desactivado y proveedores simulados. La ruta de entrega verifica cuenta, rol, imagen y plan guardado; las eliminaciones y sustituciones requieren un proceso de recuperación separado.

El registro local incluye **26 controles aprobados**, con **11 pruebas Python** y **seis planes Terraform simulados** dentro de ese conjunto. Checkov registró **131 comprobaciones aprobadas, cero fallos y cero omisiones**. Trivy no encontró vulnerabilidades ni secretos altos o críticos en el archivo de imagen de referencia ensamblado localmente. Dos paquetes equivalentes produjeron el mismo SHA-256.

El instalador Windows fue ejercitado. La instalación nativa Linux, la construcción y ejecución con Docker Engine, GitHub alojado, la firma y AWS siguen pendientes. El análisis del archivo de imagen no valida su ejecución como contenedor.

[Evidencia y limitaciones](FINAL-ENGINEERING-REPORT.md) · [Modelo de amenazas](docs/THREAT-MODEL.md) · [AWS Well-Architected](docs/WELL-ARCHITECTED.md)

## Mapa del repositorio

| Ruta | Contenido |
| --- | --- |
| [devsecops](devsecops/) | CLI, configuración, instalación y empaquetado |
| [terraform](terraform/) | Bootstrap, workload y módulos |
| [workflows](.github/workflows/) | CI, seguridad y entrega controlada |
| [examples](examples/) | API de referencia y Dockerfile |
| [docs](docs/) | Configuración, operación y alcance comercial |

## Entrega y consultas comerciales

[Ficha comercial y piloto propuesto](COMMERCIAL-BRIEF.es.md) · [Comparar las soluciones AWS](https://github.com/emanuelgm1998-byte/emanuelgm1998-byte/blob/main/SOLUTIONS.es.md)

El candidato v1.0.0 proporciona código y documentación para evaluar una estandarización de entrega.

| Incluido | Por acordar y validar para producción |
| --- | --- |
| CLI, instaladores y configuración | Aplicaciones admitidas e incorporación del equipo |
| CI, seguridad, políticas y workflows de firma | Ejecución alojada, identidad de firma y protecciones |
| Terraform y ruta de entrega revisada | IAM, cuenta, despliegue y recuperación reales |
| Archivo fuente, SPDX, checksums y guías | Licencia, aceptación y responsabilidades de soporte |

**Ruta de evaluación:** validar localmente → revisar la incorporación con `--dry-run` → inspeccionar evidencia y configuración → acordar una integración AWS controlada.

[Descargar candidato v1.0.0](https://github.com/emanuelgm1998-byte/aws-devsecops-platform/releases/tag/v1.0.0) · [Alcance comercial](docs/COMMERCIAL.md) · [Estado de licencia](LICENSE)

Los archivos de cada release son versiones fijas; la rama principal puede contener documentación posterior. La distribución comercial requiere una licencia aprobada por el propietario.

Para definir el piloto, [contacta a Emanuel Gonzalez Michea](https://www.linkedin.com/in/emanuel-gonzalez-michea/) con el stack de aplicación, las protecciones del repositorio, el registro de artefactos, los revisores de entregas y el entorno destino. Licencia, implementación, precio y soporte se acuerdan por separado; el repositorio no incluye un servicio gestionado ni un SLA.

## Autor y credenciales

**Emanuel Gonzalez Michea** · [GitHub](https://github.com/emanuelgm1998-byte) · [LinkedIn](https://www.linkedin.com/in/emanuel-gonzalez-michea/)

Selecciona una insignia para verificar la credencial en Credly.

<a href="https://www.credly.com/badges/c7b45e88-75bf-41cf-9637-da95e00c4543"><img src="assets/aws-developer.png" width="126" height="126" alt="AWS Certified Developer – Associate"></a>
<a href="https://www.credly.com/badges/896d0fff-96f8-4eb8-8428-bc3d9430b7ce"><img src="assets/security-plus.png" width="126" height="126" alt="CompTIA Security+ ce Certification"></a>
