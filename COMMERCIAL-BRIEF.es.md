# AWS DevSecOps Platform — ficha comercial

[English](COMMERCIAL-BRIEF.md) · [Documentación técnica](README.es.md) · [Comparar soluciones](https://github.com/emanuelgm1998-byte/emanuelgm1998-byte/blob/main/SOLUTIONS.es.md)

## Decisión de negocio

**Establecer un contrato común entre repositorios, controles de seguridad y evidencia de entrega.**

Responsables de ingeniería que incorporan repositorios Python/Docker a una entrega repetible operada por su equipo.

## Piloto propuesto

Seleccionar un repositorio y un entorno destino. Revisar la incorporación con `install --into PATH --dry-run`, ejecutar controles locales y definir CI alojada y entrega AWS como etapas explícitas de aceptación.

El comprador aporta el stack de aplicación, las protecciones del repositorio, el registro de artefactos, los revisores de entregas y el entorno destino. El alcance y los entregables se acuerdan antes de intervenir su entorno.

| Entregable del piloto | Contenido que debe acordarse |
| --- | --- |
| Incorporación de repositorio | Configuración revisada y diff de vista previa para un repositorio de aplicación |
| Evidencia de entrega | Reportes de pruebas y seguridad, hashes e inventario de dependencias vinculados al código revisado |
| Transferencia de entrega | Propiedad de roles, entornos protegidos, aceptación de firma/despliegue y procedimientos de recuperación |

## Evidencia disponible y aceptación pendiente

El candidato local incluye CLI, instaladores, workflows reutilizables y Terraform. El registro aprobó 26 controles, que incluyen 11 pruebas Python y seis planes Terraform simulados. Siguen pendientes la ejecución alojada, la firma sin claves, el arranque con Docker Engine y la entrega AWS real. [Consultar el registro técnico](README.es.md#seguridad-y-validación).

**Criterios propuestos para el entorno del comprador:** Los cambios de incorporación se revisan; los controles locales pasan; la evidencia entre código y artefacto es reproducible; se prueban identidades y protecciones alojadas; una entrega autorizada demuestra firma, despliegue y rollback.

## Límites del alcance

El comprador opera el servicio de entrega. Compatibilidad, ejecución alojada e identidad cloud se validan para el repositorio seleccionado; los controles locales no demuestran esas rutas.

El comprador conserva el control de cuentas, datos, credenciales y autorizaciones. Deben acordarse responsables, costos AWS y de terceros, recuperación y tratamiento de defectos. La licencia vigente del repositorio determina los derechos actuales; servicios profesionales, hosting y soporte requieren términos separados. Este documento no fija precios, SLA ni garantiza ahorros o cumplimiento.

## Siguiente paso

[Conversar sobre el piloto](https://www.linkedin.com/in/emanuel-gonzalez-michea/) con el stack de aplicación, las protecciones del repositorio, el registro de artefactos, los revisores de entregas y el entorno destino. La primera decisión es concretar un escenario y su evidencia de aceptación.
