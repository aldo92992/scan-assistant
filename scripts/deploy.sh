#!/bin/bash
deployDir=$1
dockerFile="$deployDir/docker-compose.yml"
envFile="$deployDir/.env"
echo "Iniciando sesion en Gitlab Registry"
docker login registry.gitlab.com -u golden -p Ts7SyrsUzvf774fkeq_E
echo -e "\nEjecutando el docker-compose"
docker compose -f "$dockerFile" pull && docker compose -f "$dockerFile" --env-file "$envFile" up -d
