__author__ = "Eduardo Tuteggito Rosero"
__license__ = "GPL"
__version__ = "1.0.0"
__maintainer__ = "Eduardo Tuteggito Rosero"
__email__ = "zerhiphop@live.com"
__status__ = "Development"
__date__ = "27/February/2025"

from DeployService import DeployService

imageName = "scan-assistant"
instances = 1
workers = 1


# Instancia del servicio de despliegue
ds = DeployService(
    profileSelected="test",
    totalServices=instances,
    multiProcess=workers,
    imageName=imageName,
    version="0.1.0",
)

# Building base image
ds.buildImage(params="-iu", image="base")

# Building main image
ds.buildImage(params="-iu", image="main")

# Deploying service
ds.deploy()
