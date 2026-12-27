from dataclasses import dataclass
from typing import Mapping

from errors import BrokerError, ErrorCode
from ir import AcquisitionEffect


@dataclass(frozen=True)
class SafeRho:
    """Allowlisted relation envelope and explicit source-to-target domain mapping."""

    allowed_relations: frozenset[tuple[str, str, str]]
    target_mapping: Mapping[str, str]

    def authorize(self, effect: AcquisitionEffect) -> None:
        relation = (effect.source_domain, effect.relation, effect.target_domain)
        mapped_target = self.target_mapping.get(effect.source_domain)
        if relation not in self.allowed_relations or mapped_target != effect.target_domain:
            raise BrokerError(ErrorCode.POLICY_DENIED, "effect is outside the Safe_rho envelope")
