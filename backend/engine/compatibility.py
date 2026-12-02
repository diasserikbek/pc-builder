from pydantic import BaseModel, ConfigDict

from backend.engine.parts import Build


class Problem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    code: str
    message: str


def check_socket(build: Build) -> list[Problem]:
    problems: list[Problem] = []
    if build.cpu.socket != build.motherboard.socket:
        problems.append(
            Problem(
                code="socket_mismatch",
                message=(
                    f"{build.cpu.name} uses socket {build.cpu.socket}, "
                    f"but {build.motherboard.name} has socket {build.motherboard.socket}."
                ),
            )
        )
    return problems


def check_memory_type(build: Build) -> list[Problem]:
    problems: list[Problem] = []
    if build.ram.memory_type != build.motherboard.memory_type:
        problems.append(
            Problem(
                code="memory_type_mismatch",
                message=(
                    f"{build.ram.name} uses {build.ram.memory_type}, "
                    f"but {build.motherboard.name} supports {build.motherboard.memory_type}."
                ),
            )
        )
    return problems
