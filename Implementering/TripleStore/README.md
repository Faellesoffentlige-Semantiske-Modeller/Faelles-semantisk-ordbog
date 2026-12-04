# Apache Jena Fuseki (Docker)

This folder contains a Docker setup for running Apache Jena Fuseki using a custom multi-stage Docker build.

The image:

- Downloads and verifies the official Apache Fuseki distribution
- Runs Fuseki via the fuseki-server script (not a single JAR)
- Uses a non-root user
- Persists data under /fuseki
- Includes tini and a custom docker-entrypoint.sh
- Supports basic authentication via shiro.ini
- Creates its datasets from a Fuseki config file (`config/datasets.ttl`)

## Run with Docker Compose

A minimal docker-compose-fuseki.yml is provided in this folder. 

Before starting, create the password secret file:

```shell
echo "yourpassword" > secrets/ADMIN_PASSWORD.txt
```

Then start the container:

```shell
docker compose -f docker-compose-fuseki.yml up --build
```

Fuseki will be available at: <http://localhost:3030>

## Data persistence

All datasets, configuration, and logs are stored in the Docker volume: ` /fuseki `

This ensures data survives container restarts.

## Authentication

Basic authentication is enabled via `shiro.ini`. The admin password is read from the Docker secret at `secrets/ADMIN_PASSWORD.txt`.

On every startup, the entrypoint hashes the plaintext password using the Shiro argon2id hasher and writes it into `shiro.ini`.

### Changing the

1. Update `secrets/ADMIN_PASSWORD.txt` with the new password
2. Restart the container — the new hash is generated and applied automatically

## Datasets

The datasets are defined in [`config/datasets.ttl`](config/datasets.ttl), which the compose files mount at `/fuseki-config` and pass to Fuseki with `--config`. Fuseki accepts only one config file, so all datasets are in that file:

| Dataset                 | Storage | Lucene text index |
|-------------------------|---------|-------------------|
| `Metadataordbog`        | TDB2    | yes               |
| `Organisationsregister` | TDB2    | no                |

The text index covers the text predicates an upload can produce (labels, descriptions, SKOS notes and so on). The mapping is documented in the config file. Add a `text:map` entry there to index another predicate.

**Changing the text index mapping does not re-index existing data.** Only triples written afterwards are indexed. To rebuild the index for what is already stored, stop Fuseki, delete the `Metadataordbog-text` directory under `/fuseki/databases`, and run `java -cp /jena-fuseki/fuseki-server.jar jena.textindexer --desc=/fuseki-config/datasets.ttl`. Or upload the vocabularies again.

The entrypoint does not create datasets; add them to `datasets.ttl`.