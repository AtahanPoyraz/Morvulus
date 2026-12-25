"""Payload pipeline for generating, obfuscating, and compiling payloads.

This module defines the :class:`PayloadPipeline` class, which orchestrates
the complete payload generation process.
"""

from pathlib import Path

from core.builder import compile_payload, create_payload, obfuscate_payload
from core.parser import extract_requirements


class PayloadPipeline:
    """Orchestrate the payload generation process."""

    @staticmethod
    def generate(source: Path, name: str, variables: dict[str, str], icon: Path | None, output: Path) -> Path:
        """Generate, obfuscate, and compile a payload.

        Args:
            source: Path to the payload source code.
            name: Name assigned to the generated payload.
            variables: Mapping of variable names to their values for template substitution.
            icon: Optional path to the executable icon.
            output: Directory where the compiled payload is saved.

        Returns:
            Path to the compiled payload.
        """
        created_payload_path: Path = create_payload(
            source=source,
            name=name,
            variables=variables,
        )

        obfuscated_payload_path: Path = obfuscate_payload(
            source=created_payload_path,
            name=name,
        )

        compiled_payload_path: Path = compile_payload(
            source=obfuscated_payload_path,
            name=name,
            requirements=extract_requirements(source),
            icon=icon,
            output=output,
        )

        return compiled_payload_path
