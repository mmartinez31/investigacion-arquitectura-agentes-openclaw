# Anypoint Platform API catalog (consumption + architecture data pulls)

Canonical list of the Anypoint Platform APIs used to pull real platform data: subscription,
deployments, CPU/memory time series, billed flows, and API Manager instances. Endpoints marked
**(no doc oficial)** are not covered by a public MuleSoft reference page; they were derived from the
platform UI traffic or from the `mulesoft-apimanager-usage` reference app. Re-validate before each run.

Use placeholders, never hardcoded tenant values: `{org}` = organization id, `{envId}` = environment
id, `{deploymentId}` = CH2.0 deployment id, `{datasourceId}` and `{db}` = Anypoint Monitoring
visualizer datasource id and InfluxDB name (both per-tenant, discovered at runtime).

## Hosts and auth
- Control plane: US `https://anypoint.mulesoft.com`, EU `https://eu1.anypoint.mulesoft.com`. An org
  lives on exactly one plane; try US first, fall back to EU on 401/404.
- Maven / Exchange artifacts: `https://maven.anypoint.mulesoft.com/api/v3/maven`.
- Auth: OAuth2 client_credentials with a read-only Connected App.
  - `POST /accounts/api/v2/oauth2/token` body `{"grant_type":"client_credentials","client_id":...,"client_secret":...}` (JSON), returns `access_token`. Cache ~25 min.
  - Send `Authorization: Bearer <token>` on every call. Never write client_id/secret or tokens into deliverables.

## Access Management and subscription
| Method | Path | Returns / used for | Docs |
|---|---|---|---|
| GET | `/accounts/api/me` | Identity of the connected app, its org id | Connected Apps |
| GET | `/accounts/api/organizations/{org}` | Entitlements, subscription type, identity provider | (no doc oficial) |
| GET | `/accounts/api/organizations/{org}/environments` | Environment list and ids (Design/Dev/preProd/Production) | Environments |
| GET | `/accounts/api/organizations/{org}/connectedApplications` | Connected apps registered in the org | Connected Apps |

## Application Manager (CloudHub 2.0 deployments): the vCores source
| Method | Path | Returns / used for | Docs |
|---|---|---|---|
| GET | `/amc/application-manager/api/v2/organizations/{org}/environments/{envId}/deployments` | App list per env: `items[].id`, `name`, `application.status` | App Manager API |
| GET | `/amc/application-manager/api/v2/organizations/{org}/environments/{envId}/deployments/{deploymentId}` | Per-app size: `application.vCores` (per replica), `target.replicas`, `target.deploymentSettings.instanceType` and `runtimeVersion`, `application.ref` (groupId/artifactId/version for Maven). **Reserved vCores = vCores × replicas.** | App Manager API |
| GET | `/amc/application-manager/api/v2/organizations/{org}/environments/{envId}/deployments/{deploymentId}/specs` | Deployment spec history: each entry has `application.vCores`, `target.replicas`, `createdAt`. Gives the date the app reached its **current** size ("tamaño vigente desde") and whether it changed inside the metric window. | (no doc oficial) |

## Anypoint Monitoring: CPU and memory time series (the utilization source)
Anypoint Monitoring exposes a Grafana/visualizer datasource proxy that accepts InfluxQL. This is what
backs the Monitoring dashboards; there is no public REST contract, so treat it as **(no doc oficial)**.

- `GET /monitoring/api/visualizer/api/datasources/proxy/{datasourceId}/query?db={db}&q={InfluxQL}&epoch=ms`
- Discover `{datasourceId}` and `{db}`: `GET /monitoring/api/visualizer/api/datasources` lists the
  tenant datasources (id + database name). The db name is tenant-specific (e.g. an org-named InfluxDB).
- Measurements and fields:
  - `jvm.cpu.operatingsystem`, field `cpu` = CPU as a **fraction (0-1) of the pod's vCore limit**. Multiply by 100 for percent. Sustained load = `percentile("cpu",95)`.
  - `jvm.memory`, fields `heap_used` and `heap_total` in **bytes** (divide by 1048576 for MB).
- Filter tags: `org_id`, `env_id`, `app_id` (the app id is the deployment `name`).
- Exact queries used (two statements in one call, results index 0 = CPU, 1 = memory):
  ```
  SELECT mean("cpu"), max("cpu"), percentile("cpu",95), percentile("cpu",99), count("cpu")
    FROM "jvm.cpu.operatingsystem"
   WHERE ("org_id" = '{org}' AND "env_id" = '{envId}' AND "app_id" = '{app}') AND time >= now() - 150d;
  SELECT mean("heap_used"), max("heap_used"), max("heap_total")
    FROM "jvm.memory"
   WHERE ("org_id" = '{org}' AND "env_id" = '{envId}' AND "app_id" = '{app}') AND time >= now() - 150d
  ```
- Window: Anypoint Monitoring retains ~150 days. To compare a metric against the app's **current**
  size, set `time >=` the size-change date from `/specs` (so a resized app is measured only since the
  change). `count("cpu")` = data points; 0 means no series in the window (app idle or never reported).

## Metering / Usage: billed flows (the flows source)
| Method | Path | Returns / used for | Docs |
|---|---|---|---|
| POST | `/metering/usage/api/v1/meters:search` | Billed runtime usage. Flow metering fields `mule_flow_count` and `max_concurrent_time` (the **Max Concurrent** monthly peak that MuleSoft bills against the flow entitlement). | usage-metrics (concept only) |
| GET | `/metering/usage/api/v1/organizations/{org}/usage/resources` | CPU/memory usage resources rollup | (no doc oficial) |

Endpoints confirmed from the `mulesoft-apimanager-usage` reference app config
(`runtime.actual.usage.metrics.path=/metering/usage/api/v1/meters:search`, base
`/metering/usage/api/v1`). The billed-flows concept (event source or APIkit-generated flow, aggregated
as Max Concurrent per month) is documented at `docs.mulesoft.com/general/usage-metrics`.

## API Manager: registered API instances
| Method | Path | Returns / used for | Docs |
|---|---|---|---|
| GET | `/apimanager/api/v1/organizations/{org}/environments/{envId}/apis` | API instances registered in API Manager (separate proxies vs APIkit-fronted APIs) | API Manager API |

## Exchange / Maven: app code and API specs (static flow count)
- Download app code to count flows statically (APIkit operations + main + console):
  `GET https://maven.anypoint.mulesoft.com/api/v3/maven/{groupId}/{artifactId}/{version}/{artifactId}-{version}-mule-application.jar`
  (fall back to `{artifactId}-{version}.jar`). The jar is a zip; the Mule config XMLs are inside.
- The dereferenced OpenAPI ("fat-oas") per asset is published in Exchange and gives operation counts
  per APIkit API. Exchange Experience API base: `/exchange/api/v2/...` (see Exchange docs).

## Runtime Fabric / Private Spaces (architecture doc only, not consumption)
| Method | Path | Returns / used for | Docs |
|---|---|---|---|
| GET | `/runtimefabric/api/organizations/{org}/privatespaces` (+ `/{id}`, `/{id}/connections`) | Private space CIDR, internal DNS, static IPs, VPN/Transit Gateway. **Never export VPN PSKs.** | Private Spaces |

## Reuse on any tenant (discovery order)
1. Token from the Connected App, pick US vs EU by which plane returns the org.
2. `/accounts/api/me` -> org id; `/accounts/api/organizations/{org}/environments` -> env ids.
3. `/monitoring/api/visualizer/api/datasources` -> datasource id + db name for that tenant.
4. Then the per-app loops: deployments -> deployment detail -> specs -> Monitoring query.
