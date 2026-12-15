# Docker course environment

The Makefile follows ELA's `l_` local / unprefixed multiarch publishing pattern.
Docker repository names must be lowercase: the requested images are named
`gsp_course:0.1` and `ea42gh/gsp_course:0.1`.

The image extends `ea42gh/julia-python-jupyter:1.0`, installs the active package
with its notebook/development extras, and includes the course files. It runs
JupyterLab as the base image's non-root `jovyan` user and retains the Julia,
Python, and Jupyter environment provided by that base. Additional R and legacy
graph backends are not installed here. The base tag and dependency ranges can
change; this is not a frozen release environment.

## Local build and use

Start Docker Desktop with Linux containers, then from the repository root:

```text
make l_gsp_course
make check_docker
make check_notebooks_docker
make l_gsp_course_run
```

The build loads the host architecture into Docker and assigns three tags:
`gsp_course:0.1`, `gsp_course:latest`, and `ea42gh/gsp_course:0.1`.
It does not upload an image. Use the token-bearing URL printed by JupyterLab
at `http://127.0.0.1:8888`; select the **Python (Graph GSP)** kernel.
The run target binds only the loopback interface and retains Jupyter's default
token authentication. Set `PORT=8889` to use another host port.

The checkout is mounted at `/home/jovyan/GSP_course`, so edits persist on the
host. On Linux the mounted checkout must be writable by UID/GID 1000, or run
the container with your own UID/GID and a writable HOME. To use only the files
baked into the image instead:

```text
docker run --rm -it -p 127.0.0.1:8888:8888 gsp_course:0.1
```

Edits inside that unmounted container disappear when it exits.

## Docker Hub

Authenticate with `docker login`. For the multiarch release:

```text
make gsp_course
```

This builds `linux/amd64` and `linux/arm64` and pushes the manifest and images
as `ea42gh/gsp_course:0.1`. The builder needs support for both platforms.
Docker Desktop normally supplies it. If needed, create a container builder:

```text
docker buildx create --name gsp-builder --driver docker-container --use
docker buildx inspect --bootstrap
```

For a single-architecture upload of the existing local image, use `make push`.
That replaces the Hub tag with just the locally built architecture; prefer
`make gsp_course` when distributing to both Intel/AMD and ARM students.
Only the versioned Hub tag is published; `latest` is a local convenience tag.

Override `COURSE_VERSION`, `HUB_USER`, `BASE_IMAGE`, or `PLATFORMS` as needed;
`NO_CACHE=1` disables build caching. `make info` prints image settings.

Without Make, the equivalent local build is:

```text
docker buildx build -f binder/Dockerfile.gsp_course --build-arg COURSE_VERSION=0.1 -t gsp_course:0.1 -t gsp_course:latest -t ea42gh/gsp_course:0.1 --load .
```

References: [Docker image naming and tags](https://docs.docker.com/reference/cli/docker/image/tag/),
[multi-platform builds](https://docs.docker.com/build/building/multi-platform/).
