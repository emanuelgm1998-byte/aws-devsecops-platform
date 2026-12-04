![AWS DevSecOps Platform con un grifo dorado sobre fondo azul marino.](assets/banner.es.svg)

# AWS DevSecOps Platform

**Entrega segura de software. Infraestructura reproducible.**

Versión 1.0.0 · Serie de arquitectura AWS 02/07 · [English](README.md)

Plataforma reutilizable para que equipos de SaaS e infraestructura validen, empaqueten y entreguen aplicaciones en su propia cuenta AWS. Una configuración YAML alimenta la CLI Python, los workflows reutilizables de GitHub Actions y los módulos Terraform. La validación local comienza sin credenciales AWS y el despliegue futuro requiere una aprobación independiente.

[Inicio rápido](#inicio-rápido) · [Informe de ingeniería](FINAL-ENGINEERING-REPORT.md) · [Archivos de la versión](https://github.com/emanuelgm1998-byte/aws-devsecops-platform/releases/tag/v1.0.0)

## Valor para el equipo

Cuando los escaneos, la firma de imágenes y Terraform se administran por separado, cuesta comprobar qué imagen pasó los controles y qué plan se aprobó. La plataforma conecta esas etapas mediante resultados de validación, digests de imagen y un plan guardado cuyo SHA-256 debe coincidir antes de aplicar cambios.

## Arquitectura

![Arquitectura del entorno local, GitHub Actions y la cuenta AWS del comprador](architecture/diagrams/high-level.svg)

El entorno local valida y empaqueta. GitHub Actions coordina los controles y la revisión futura. En AWS, el bootstrap administra el estado S3 y la federación OIDC. El stack de aplicación administra ECR, ECS y la red opcional según la configuración. [Diagramas y archivos editables](architecture/diagrams/README.md)

| Perfil | Alcance |
| --- | --- |
| Starter | Instalador local, CI reutilizable, escaneos y reportes JSON sin requerir AWS. |
| Professional | Agrega reportes HTML, módulos AWS y workflows de publicación firmada y despliegue. |
| Enterprise | Agrega políticas OPA obligatorias, configuración por entorno y mecanismos de revisión. |

Se puede usar de forma autónoma, integrar en un repositorio existente, referenciar infraestructura AWS o conectar con AWS Secure Cloud Foundation. [Contrato de configuración](docs/CONFIGURATION.md) · [Estimaciones de costos](COST-ESTIMATION.md)

## Inicio rápido

Desde el proyecto, con Python 3.10–3.14 instalado:

**Windows PowerShell**

```powershell
.\scripts\install.ps1
.\.venv\Scripts\python.exe -m devsecops configure --profile professional
.\.venv\Scripts\python.exe -m devsecops validate
```

**Linux Bash**

```bash
bash scripts/install.sh
.venv/bin/python -m devsecops configure --profile professional
.venv/bin/python -m devsecops validate
```

[Guía operativa en español](docs/GUIA-OPERATIVA.es.md) · [Despliegue futuro autorizado](docs/DEPLOYMENT.md)

## Evidencia y distribución

La entrega pasó **26 comprobaciones locales**, incluidas las suites de Python y Terraform simulado. El ZIP se construyó dos veces con el mismo SHA-256 y se verificó tras extraerlo. Trivy analizó un archivo de imagen de referencia sin hallazgos altos o críticos. Quedan pendientes la ejecución nativa en Linux, el arranque con Docker, los workflows alojados, la firma keyless y el despliegue real en AWS.

La versión candidata incluye código completo, inventario SPDX y sumas de verificación. La licencia comercial definitiva está pendiente de decisión del propietario. [Informe de ingeniería](FINAL-ENGINEERING-REPORT.md) · [Alcance comercial](docs/COMMERCIAL.md)

## Autor y credenciales

**Emanuel Gonzalez Michea** · [GitHub](https://github.com/emanuelgm1998-byte) · [LinkedIn](https://www.linkedin.com/in/emanuel-gonzalez-michea/)

Selecciona un sello para verificar la credencial en Credly.

<a href="https://www.credly.com/badges/c7b45e88-75bf-41cf-9637-da95e00c4543"><img src="assets/aws-developer.png" width="126" height="126" alt="AWS Certified Developer – Associate" title="AWS Certified Developer – Associate"></a>
<a href="https://www.credly.com/badges/896d0fff-96f8-4eb8-8428-bc3d9430b7ce"><img src="assets/security-plus.png" width="126" height="126" alt="CompTIA Security+ ce Certification" title="CompTIA Security+ ce Certification"></a>
