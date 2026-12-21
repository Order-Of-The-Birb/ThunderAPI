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
	required_rp: int = Field(alias = "requiredRP")
	train_cost: int = Field(alias = "trainCost")
	expert_cost: int = Field(alias = "expertCost")
	ace_cost_ge: int = Field(alias = "aceCostGE")
	ace_cost_rp: int = Field(alias = "aceCostRP")
	repair_time_hrs: EconomyByMode = Field(alias = "repairTimeHrs")
	repair_time_hrs_no_crew: EconomyByMode = Field(alias = "repairTimeHrsNoCrew")
	repair_cost: EconomyByMode = Field(alias = "repairCost")
	repair_cost_per_min: EconomyByMode = Field(alias = "repairCostPerMin")
	repair_cost_full_upgraded: EconomyByMode | None = Field(alias = "repairCostFullUpgraded")
	battle_time_award: EconomyByMode = Field(alias = "battleTimeAward")
	avg_award: EconomyByMode = Field(alias = "avgAward")
	reward_multiplier: EconomyByMode = Field(alias = "rewardMultiplier")
	rp_multiplier: float = Field(alias = "RpMultiplier")
	battle_time: EconomyByMode = Field(alias = "battleTime")
	rank: int
	battle_rating: EconomyByMode = Field(alias = "battleRating")
	country: str
	unit_class: str = Field(alias = "unitClass")
	speed: float | None
	max_ammo: int | None = Field(alias = "maxAmmo")
	max_flight_time_minutes: int | None = Field(alias = "maxFlightTimeMinutes")
	required_unit: str | None = Field(alias = "requiredUnit")
	crew_count: int | None = Field(alias = "crewCount")
	gives_nation_bonus: bool = Field(alias = "givesNationBonus")
	has_customizable_weapons: bool
	turret_speed: tuple[float, float] | None = Field(alias = "turretSpeed")
	hide_unless_owned: bool = Field(alias = "hideUnlessOwned")
