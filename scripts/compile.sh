#!/bin/bash
###################################  PARAMS  ###################################
#self.compileFile, params, image, profileSelected
IMAGE_PROFILE=$3
IMAGE_NAME=$4
IMAGE_VERSION=$5
echo "CONSTRUYENDO IMAGEN $IMAGE_NAME PARA $IMAGE_PROFILE-$IMAGE_VERSION"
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
function check_root {
    if [[ $(id -u) -ne 0 ]]; then
        cecho "Ejecute este script como root"
        exit 1
    fi
}

function usage {
    echo
    echo "Uso: compile.sh [-iu {main, base}]"
    echo "Compila los proyectos, crea la imagen docker y sube la imagen al gitlab"
    echo "  -i {main, base} {prod, test}      crea la imagen docker"
    echo "  -u {main, base} {prod, test}      sube la imagen al gitlab registry"
    exit 1
}

# Verifica si el proceso anterior finalizó correctamente
function check_success {
    if [[ $1 -eq 0 ]]; then
        cecho 2 "OK"
    else
        cecho 3 "ERROR"
        exit 1
    fi
}

#####################################  LÓGICA DE CONSTRUCCIÓN Y SUBIDA DE IMÁGENES  #####################################

function image_main {
    local name="registry.gitlab.com/golden-gd/servers-files/$IMAGE_NAME:$IMAGE_PROFILE-$IMAGE_VERSION"
    cecho 1 "Creando imagen: $name"
    docker build -t ${name} -f ../Dockerfile ..
    check_success $?
}

function image_base {
    local name="registry.gitlab.com/golden-gd/servers-files/$IMAGE_NAME:$IMAGE_PROFILE-$IMAGE_VERSION"
    cecho 1 "Creando imagen: $name"
      docker build -t ${name} -f ../Dockerfile.base ..
    check_success $?
}

function upload_main {
    local name="registry.gitlab.com/golden-gd/servers-files/$IMAGE_NAME:$IMAGE_PROFILE-$IMAGE_VERSION"
    cecho 1 "Subiendo imagen: $name"
    docker push ${name}
    check_success $?
}

function upload_base {
    local name="registry.gitlab.com/golden-gd/servers-files/$IMAGE_NAME:$IMAGE_PROFILE-$IMAGE_VERSION"
    cecho 1 "Subiendo imagen: $name"
    docker push ${name}
    check_success $?
}

function main {
    OPTS=":ciu"
    while getopts "${OPTS}" opt; do
        case ${opt} in
            \?)
                cecho 3 "Parámetro no válido ($1)" >&2
                usage
            ;;
        esac
    done

    eval "FIRSTARG=\${${OPTIND}}"
    if [[ -z "${FIRSTARG}" ]]; then
        cecho 3 "Debe especificar el nombre del proyecto"
        usage
    fi
    OPTIND=1
    FIRSTARG=${FIRSTARG,,}
    while getopts "${OPTS}" opt; do
        case ${opt} in
            i)
                cecho 1 $LINE
                cecho 2 "              C R E A N D O   I M A G E N   D O C K E R"
                cecho 1 $LINE

                case $FIRSTARG in
                    main)
                        image_main
                    ;;
                    base)
                        image_base
                    ;;
                    *)
                        cecho 3 "Valor del parametro ($2) incorrecto" >&2
                        usage
                    ;;
                esac
            ;;
            u)
                cecho 1 $LINE
                cecho 2 "       S U B I E N D O   I M A G E N E S   A L   G I T L A B"
                cecho 1 $LINE

                cecho 1 "Iniciar sesion en Gitlab"
                docker login registry.gitlab.com
                check_success $?

                case $FIRSTARG in
                    main)
                        upload_main
                    ;;
                    base)
                        upload_base
                    ;;
                    *)
                        cecho 3 "Valor del parametro ($2) incorrecto" >&2
                        usage
                    ;;
                esac
            ;;
          *)
              cecho 3 "Valor del parametro ($1) incorrecto" >&2
              usage
              ;;
        esac
    done
    if [[ $OPTIND -eq 2 ]]; then
        shift $OPTIND
    else
        cecho 3 "Parámetro no válido (${OPTIND})" >&2
        usage
    fi

    if [[ $# -ge 4 ]]; then
        main $@
    fi
    exit 0
}

if [[ $# -eq 0 ]]; then
    usage
else
  echo $@
    main $@
fi

