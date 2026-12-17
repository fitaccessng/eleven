def validate_generated_player(player: dict) -> None:
    age = player["age"]
    if not 15 <= age <= 40:
        raise ValueError("Generated player age must be between 15 and 40")
    if player["true_potential"] < player["current_ability"]:
        raise ValueError("True potential cannot be below current ability")

    positions = [p for p in player["position_records"] if p["is_primary"]]
    if positions and positions[0]["position"] == "GK":
        attrs = player["attribute_records"]
        if attrs["goalkeeping"] < 50:
            raise ValueError("Goalkeeper must have a minimum goalkeeping attribute")
