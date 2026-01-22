#!/bin/bash

machine=$1
container=$2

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

cecho 1 $LINE
cecho 2 "  R E V I S I Ó N   D E   L O G S   D E   A P L I C A C I Ó N    D E S P L E G A D A"
cecho 1 $LINE
ssh -i ~/.ssh/id_ed25519 $machine "docker logs -f $container"