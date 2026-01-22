__author__ = "Eduardo Tuteggito Rosero"
__license__ = "GPL"
__version__ = "1.0.0"
__maintainer__ = "Eduardo Tuteggito Rosero"
__email__ = "zerhiphop@live.com"
__status__ = "Development"
__date__ = "27/February/2025"

import os
import yaml
from subprocess import check_call

from loguru import logger

from dockerfile import dockerfile


class DeployService:
    def __init__(
        self,
        profileSelected="test",
        totalServices=3,
        multiProcess=10,
        imageName=None,
        version=None,
    ):
        self.deployFile = "./DoDeployAuto.sh"
        self.logsFile = "./WatchLogs.sh"
        self.compileFile = "./compile.sh"
        self.__lastService = imageName
        self.__validateProfileSelected(profileSelected)
        self.__validateImageName(imageName)
        self.__validateVersion(version)
        self.__changeCompileFilePermissions()
        self.__changeDeployFilePermissions()
        self.__changeWatchLogsFilePermissions()
        self.TOTAL_SERVICES = totalServices
        self.PROFILE_SELECTED = (
            profileSelected if not profileSelected == "dev" else "prod"
        )
        self.NUM_MULTI_PROCESSES = multiProcess
        self.SERVICE_BASE_NAME = imageName
        self.IMAGE = f"registry.gitlab.com/golden-gd/servers-files/{self.imageName}:{self.PROFILE_SELECTED}-{self.IMAGE_VERSION}"
        self.RESTART = "unless-stopped"
        self.MACHINE = None
        self.MACHINES = []
        self.MACHINES_OPTIONS = {
            "test": ["d3v60ld@51.159.58.3"],
            "prod": ["d3v60ld@no.ip.yet"],
            "local": ["tuteggito@localhost"],
        }
        self.CLIENT = "clt-{}-{}"
        self.__createDockerfile()

    def __validateProfileSelected(self, profileSelected):
        if profileSelected:
            self.PROFILE_SELECTED = profileSelected
        else:
            logger.error("Debe proporcionar el perfil de despliegue")

    def __validateImageName(self, imageName):
        if imageName:
            self.imageName = imageName
        else:
            logger.error("Debe proporcionar el nombre de la imagen")

    def __validateVersion(self, version):
        if version:
            self.IMAGE_VERSION = version
        else:
            logger.error("Debe proporcionar el nombre de la imagen")

    def __changeCompileFilePermissions(self):
        try:
            os.chmod(self.compileFile, 0o755)
        except Exception as e:
            logger.error(f"No se puede cambiar permisos al archivo {self.compileFile}")
            logger.error(e)

    def __changeDeployFilePermissions(self):
        try:
            os.chmod(self.deployFile, 0o755)
        except Exception as e:
            logger.error(f"No se puede cambiar permisos al archivo {self.deployFile}")
            logger.error(e)

    def __changeWatchLogsFilePermissions(self):
        try:
            os.chmod(self.logsFile, 0o755)
        except Exception as e:
            logger.error(f"No se puede cambiar permisos al archivo {self.logsFile}")
            logger.error(e)

    def __createDockerfile(self):
        with open("../Dockerfile", "w") as d:
            myDockerfile = dockerfile.format(
                self.PROFILE_SELECTED, self.IMAGE_VERSION
            ).strip()
            d.write(myDockerfile)

    def __configure(self):
        self.MACHINES = self.MACHINES_OPTIONS.get(
            self.PROFILE_SELECTED, ["tuteggito@localhost"]
        )

    def deploy(self):
        self.__configure()
        count = 0
        lastMachine = None
        try:
            for machine in self.MACHINES:
                lastMachine = machine
                logger.info(f"Realizando deploy en la máquina [{machine}]")
                count += 1
                self.MACHINE = f"m{count}"
                self.__buildDockerCompose(machine)
                logger.info(
                    "Ejecutando commando [%s '%s']" % (self.deployFile, machine)
                )
                check_call("%s '%s'" % (self.deployFile, machine), shell=True)

            if self.__lastService:
                check_call(
                    "%s '%s' '%s'" % (self.logsFile, lastMachine, self.__lastService),
                    shell=True,
                )
        except Exception as e:
            logger.error(
                f"No se puede realizar el deploy en la máquina [{lastMachine}]"
            )
            logger.error(e)

    def __getDeploy(self):
        return {"resources": {"limits": {"memory": "4G"}}}

    def __getLogging(self):
        return {"options": {"max-size": "50m"}}

    def __getEnvironment(self, instance, machine):
        self.CLIENT.format(self.MACHINE, instance)
        return [
            f"PROFILE_ACTIVE={self.PROFILE_SELECTED}",
        ]

    def __getServices(self, machine):
        services = {}
        for i in range(self.TOTAL_SERVICES):
            count = i + 1
            name = (
                self.SERVICE_BASE_NAME + f"-{count}"
                if self.TOTAL_SERVICES > 1
                else self.SERVICE_BASE_NAME
            )
            self.__lastService = name
            services[name] = {
                "image": self.IMAGE,
                "restart": self.RESTART,
                "container_name": name,
                "environment": self.__getEnvironment(count, machine),
                "ports": ["8000:8000"],
                "deploy": self.__getDeploy(),
                "logging": self.__getLogging(),
            }
        return services

    def __buildDockerCompose(self, machine):
        dockerCompose = {
            "services": self.__getServices(machine),
        }
        with open("../docker/docker-compose.yml", "w") as file:
            yaml.dump(dockerCompose, file, sort_keys=False)

    def buildAllImages(self, params="-iu"):
        try:
            self.buildImage(params, "base")
            self.buildImage(params, "main")
        except Exception as e:
            logger.error("Error al construir imágenes")
            logger.error(e)

    def buildImage(self, params="-iu", image="base"):
        try:
            imageName = (
                f"{self.SERVICE_BASE_NAME}-{image}"
                if image == "base"
                else self.SERVICE_BASE_NAME
            )
            profileSelected = self.PROFILE_SELECTED
            logger.info(f"Construyendo imagen [{image}]")
            logger.info(
                "Ejecutando comando [%s '%s' '%s' '%s' '%s' '%s']"
                % (
                    self.compileFile,
                    params,
                    image,
                    profileSelected,
                    imageName,
                    self.IMAGE_VERSION,
                )
            )
            check_call(
                "%s '%s' '%s' '%s' '%s' '%s'"
                % (
                    self.compileFile,
                    params,
                    image,
                    profileSelected,
                    imageName,
                    self.IMAGE_VERSION,
                ),
                shell=True,
            )
        except Exception as e:
            logger.error(f"Error al construir imagen [{image}]")
            logger.error(e)
