from pydantic import BaseModel, Field


class LocalizationModel(BaseModel):
    short: str
    long: str


class EconomyByMode(BaseModel):
	arcade: float | None
	realistic: float | None
	simulator: float | None
	realistic_ground: float | None
	simulator_ground: float | None


class UnitEconomyModel(BaseModel):
	price: int
	required_rp: int = Field(alias="requiredRP", serialization_alias="required_rp")
	train_cost: int = Field(alias="trainCost", serialization_alias="train_cost")
	expert_cost: int = Field(alias="expertCost", serialization_alias="expert_cost")
	ace_cost_ge: int = Field(alias="aceCostGE", serialization_alias="ace_cost_ge")
	ace_cost_rp: int = Field(alias="aceCostRP", serialization_alias="ace_cost_rp")
	repair_time_hrs: EconomyByMode = Field(alias="repairTimeHrs", serialization_alias="repair_time_hrs")
	repair_time_hrs_no_crew: EconomyByMode = Field(alias="repairTimeHrsNoCrew", serialization_alias="repair_time_hrs_no_crew")
	repair_cost: EconomyByMode = Field(alias="repairCost", serialization_alias="repair_cost")
	repair_cost_per_min: EconomyByMode = Field(alias="repairCostPerMin", serialization_alias="repair_cost_per_min")
	repair_cost_full_upgraded: EconomyByMode | None = Field(alias="repairCostFullUpgraded", serialization_alias="repair_cost_full_upgraded")
	battle_time_award: EconomyByMode = Field(alias="battleTimeAward", serialization_alias="battle_time_award")
	avg_award: EconomyByMode = Field(alias="avgAward", serialization_alias="avg_award")
	reward_multiplier: EconomyByMode = Field(alias="rewardMultiplier", serialization_alias="reward_multiplier")
	rp_multiplier: float = Field(alias="RpMultiplier", serialization_alias="rp_multiplier")
	battle_time: EconomyByMode = Field(alias="battleTime", serialization_alias="battle_time")
	rank: int
	battle_rating: EconomyByMode = Field(alias="battleRating", serialization_alias="battle_rating")
	country: str
	unit_class: str = Field(alias="unitClass", serialization_alias="unit_class")
	speed: float | None
	max_ammo: int | None = Field(alias="maxAmmo", serialization_alias="max_ammo")
	max_flight_time_minutes: int | None = Field(alias="maxFlightTimeMinutes", serialization_alias="max_flight_time_minutes")
	required_unit: str | None = Field(alias="requiredUnit", serialization_alias="required_unit")
	crew_count: int | None = Field(alias="crewCount", serialization_alias="crew_count")
	gives_nation_bonus: bool = Field(alias="givesNationBonus", serialization_alias="gives_nation_bonus")
	has_customizable_weapons: bool
	turret_speed: tuple[float, float] | None = Field(alias="turretSpeed", serialization_alias="turret_speed")
	hide_unless_owned: bool = Field(alias="hideUnlessOwned", serialization_alias="hide_unless_owned")
