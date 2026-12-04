PROFILES = {"standard", "limited_mobility", "step_free", "assistance_required"}


def profile_status(profile: str, floor_id: str, has_route: bool) -> tuple[str, str | None]:
    if profile not in PROFILES:
        raise ValueError("Unsupported accessibility profile")
    if profile in {"step_free", "assistance_required"} and floor_id != "floor-1":
        return "assistance_required", "The modeled building has no verified step-free emergency connection from this upper floor; ordinary elevators are excluded."
    if profile in {"step_free", "assistance_required"} and not has_route:
        return "assistance_required", "No acceptable modeled route is available for this profile."
    return "available", None
