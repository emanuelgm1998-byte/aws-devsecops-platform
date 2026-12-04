# Guía de instalación y operación

## Instalación y validación local

Verifica el SHA-256 del ZIP con el fichero de sumas recibido por separado. Descomprime el paquete en un directorio nuevo. El instalador crea un entorno virtual dentro del proyecto y verifica los hashes de las dependencias de Python. Volver a ejecutarlo preserva la configuración del comprador.

| Sistema | Instalar | Ejecutar la plataforma |
|---|---|---|
| Windows | `.\scripts\install.ps1` | `.\.venv\Scripts\python.exe -m devsecops` |
| Linux | `bash scripts/install.sh` | `.venv/bin/python -m devsecops` |

Añade `configure --profile starter`, `professional` o `enterprise` para iniciar la configuración. Después ejecuta `validate`, `preflight` y `report`. Las pruebas ampliadas requieren Terraform, Git Bash o Bash, PowerShell 7 y herramientas descargadas con el instalador local. El análisis de la imagen ejecutable requiere un motor Docker Linux. Consulta [la guía rápida](../QUICKSTART.md) para los comandos de instalación de analizadores.

## Adoptar en un proyecto existente

Ejecuta `install --into RUTA --dry-run` y revisa los ficheros propuestos antes de ejecutar la integración. El instalador preserva archivos existentes y detiene la operación si hay conflictos. En modo de infraestructura existente puedes indicar VPC, subredes, grupos de seguridad, claves y una traza administrada por el propietario. La integración opcional con AWS Secure Cloud Foundation consume el mismo contrato. [Configuración](CONFIGURATION.md)

## Despliegue futuro con autorización

El dueño de la cuenta debe configurar el estado y los roles OIDC, definir un entorno protegido en GitHub y autorizar la cuenta, rama y región. Activa primero ECR. Una vez que exista un digest firmado, puedes activar ECS e indicar el digest, subredes privadas y una clave KMS compatible con CloudWatch Logs. La ruta con VPC nueva requiere un destino aprobado para los registros de flujo. El ALB público también exige habilitar el WAF administrado de forma explícita, un grupo de registros WAF, un certificado ACM, CIDR de origen y un bucket de registros del ALB.

La aprobación debe corresponder al plan guardado que se va a aplicar. La CLI valida el hash y el contexto. El fallo de una revisión o una sustitución de recursos devuelve un error. El rollback de aplicación restaura una revisión ECS aprobada con imagen firmada. Para recuperar infraestructura, revisa el estado y solicita un plan nuevo. [Despliegue autorizado](DEPLOYMENT.md) · [Operación y recuperación](OPERATIONS.md)

## Evidencia, costos y distribución

El informe diferencia pruebas aprobadas, fallidas y omitidas. La disponibilidad de herramientas, las políticas de GitHub y las condiciones de la cuenta futura afectan la aceptación. [Informe de ingeniería](../FINAL-ENGINEERING-REPORT.md) · [Estimaciones](../COST-ESTIMATION.md)
