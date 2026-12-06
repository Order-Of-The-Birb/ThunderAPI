from pydantic import BaseModel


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
	requiredRP: int
	trainCost: int
	expertCost: int
	aceCostGE: int
	aceCostRP: int
	repairTimeHrs: EconomyByMode
	repairTimeHrsNoCrew: EconomyByMode
	repairCost: EconomyByMode
	repairCostPerMin: EconomyByMode
	repairCostFullUpgraded: EconomyByMode | None
	battleTimeAward: EconomyByMode
	avgAward: EconomyByMode
	rewardMultiplier: EconomyByMode
	RpMultiplier: float
	battleTime: EconomyByMode
	rank: int
	battleRating: EconomyByMode
	country: str
	unitClass: str
	speed: float | None
	maxAmmo: int | None
	maxFlightTimeMinutes: int | None
	requiredUnit: str | None
	crewCount: int | None
	givesNationBonus: bool
	has_customizable_weapons: bool
	turretSpeed: tuple[float, float] | None
	hideUnlessOwned: bool
