@dataclass(slots=True, frozen=True)
class Part:
    t_in: float
    tau: float


PartSource = Callable[[float, Random], Part]
