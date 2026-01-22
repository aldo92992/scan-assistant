#!/bin/bash
###################################  CONSTANTES  ###################################
DATE=$(date +%Y-%m-%d)
LINE="--------------------------------------------------------------------------"

# COLORES
LBLUE="\033[1;34m"  #1
LGREEN="\033[1;32m" #2
LRED="\033[1;31m" #3
LCYAN="\033[1;36m" #4
NC="\033[0m" #No Color

###################################  FUNCIONES  ###################################
function cecho {
    if [ $1 -eq 1 ]; then
        echo -e "${LBLUE}$2${NC}"
    elif [ $1 -eq 2 ]; then
        echo -e "${LGREEN}$2${NC}"
    elif [ $1 -eq 3 ]; then
        echo -e "${LRED}$2${NC}"
    elif [ $1 -eq 4 ]; then
        echo -e "${LCYAN}$2${NC}"
    fi
}

###################################  DEFINIR VARIABLES  ###################################
deployDir=/opt/apps/inference-service
machine=$1
dockerComposeFile=$deployDir/docker-compose.yml
deployFile=$deployDir/deploy.sh
envFile=$deployDir/.env

###################################  INICIAR DESPLIEGUE EN MÄQUINA REMOTA  ###################################
cecho 1 $LINE
cecho 2 "  C O P I A N D O   A R C H I V O S   D E   D E S P L I E G U E"
cecho 1 $LINE
ssh -i ~/.ssh/id_ed25519 $machine "sudo mkdir -p $deployDir"
ssh -i ~/.ssh/id_ed25519 $machine "sudo chmod 777 $deployDir"
scp -i ~/.ssh/id_ed25519 -r ../docker/docker-compose.yml $machine:$dockerComposeFile
scp -i ~/.ssh/id_ed25519 -r ./deploy.sh $machine:$deployFile
scp -i ~/.ssh/id_ed25519 -r ../secrets/.env-dev $machine:$envFile

cecho 1 $LINE
cecho 2 "  E J E C U T A N D O   S E C U E N C I A   D E   D E S P L I E G U E"
cecho 1 $LINE
ssh -i ~/.ssh/id_ed25519 $machine "sudo chmod u+rwx $deployFile"
ssh -i ~/.ssh/id_ed25519 $machine "$deployFile $deployDir"


