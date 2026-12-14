"""Run a public-data-informed course launch scenario with synthetic operating inputs."""

import argparse
import csv
from dataclasses import asdict, dataclass, replace
import json
from math import ceil, isfinite
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def require(amount, label, minimum=0, maximum=None):
    if not isinstance(amount, (int, float)) or isinstance(amount, bool):
        raise ValueError(f"{label} must be numeric")
    if not isfinite(amount) or amount < minimum or (maximum is not None and amount > maximum):
        raise ValueError(f"{label} is out of range: {amount}")


@dataclass(frozen=True)
class Channel:
    name: str
    budget: float
    cost_per_lead: float
    application_rate: float
    qualification_rate: float
    pay_rate: float

    def __post_init__(self):
        require(self.budget, "channel budget")
        require(self.cost_per_lead, "cost per lead", 1)
        for label in ("application_rate", "qualification_rate", "pay_rate"):
            require(getattr(self, label), label, 0, 1)


@dataclass(frozen=True)
class Option:
    name: str
    weeks: int
    price: float
    reference_price: float
    elasticity: float
    capacity: int
    minimum_retained: int
    refund_rate: float
    partner_share: float
    processing_rate: float
    delivery_per_retained: float
    fixed_cost: float
    channels: tuple[Channel, ...]

    def __post_init__(self):
        for label in ("weeks", "capacity", "minimum_retained"):
            value = getattr(self, label)
            if type(value) is not int or value < 1:
                raise ValueError(f"{label} must be a positive whole number")
        if self.minimum_retained > self.capacity:
            raise ValueError("minimum retained enrolments exceeds capacity")
        for label in ("price", "reference_price"):
            require(getattr(self, label), label, 1)
        for label in ("elasticity", "delivery_per_retained", "fixed_cost"):
            require(getattr(self, label), label)
        for label in ("refund_rate", "partner_share", "processing_rate"):
            require(getattr(self, label), label, 0, 1)
        if not self.channels or len({c.name for c in self.channels}) != len(self.channels):
            raise ValueError("channels must be present and have distinct names")


@dataclass(frozen=True)
class Scenario:
    name: str
    lead_cost_multiplier: float
    pay_multiplier: float
    refund_change: float

    def __post_init__(self):
        require(self.lead_cost_multiplier, "lead cost multiplier", 0.001)
        require(self.pay_multiplier, "pay multiplier")
        require(self.refund_change, "refund adjustment", -1, 1)


@dataclass(frozen=True)
class Result:
    option: str
    scenario: str
    price: float
    leads: float
    applications: float
    qualified: float
    uncapped_bookings: float
    booked: float
    retained: float
    gross_tuition: float
    refunds: float
    net_tuition: float
    partner_cost: float
    processing_cost: float
    delivery_cost: float
    acquisition_cost: float
    fixed_cost: float
    contribution: float
    margin: float | None
    acquisition_per_retained: float | None
    break_even_bookings: int | None
    hurdle_bookings: int | None
    gate: str


def load_config(path):
    data = json.loads(Path(path).read_text())
    options = []
    for row in data["options"]:
        channels = tuple(Channel(**channel) for channel in row["channels"])
        options.append(Option(**{**row, "channels": channels}))
    cases = tuple(Scenario(**row) for row in data["scenarios"])
    if len({option.name for option in options}) != len(options):
        raise ValueError("duplicate option name")
    if len({case.name for case in cases}) != len(cases):
        raise ValueError("duplicate scenario name")
    if data["base_case"] not in {case.name for case in cases}:
        raise ValueError("base case is missing")
    require(data["target_margin"], "target margin", 0, 1)
    return data, tuple(options), cases


def channel_funnel(channel, option, scenario):
    leads = channel.budget / (channel.cost_per_lead * scenario.lead_cost_multiplier)
    applications = leads * channel.application_rate
    qualified = applications * channel.qualification_rate
    price_adjustment = (option.price / option.reference_price) ** (-option.elasticity)
    pay_rate = min(1.0, channel.pay_rate * scenario.pay_multiplier * price_adjustment)
    return leads, applications, qualified, qualified * pay_rate


def required_bookings(cost, per_booking):
    return ceil(cost / per_booking) if per_booking > 0 else None


def evaluate(option, scenario, target_margin):
    require(target_margin, "target margin", 0, 1)
    refund_rate = option.refund_rate + scenario.refund_change
    require(refund_rate, "scenario refund rate", 0, 1)
    funnels = [channel_funnel(channel, option, scenario) for channel in option.channels]
    leads, applications, qualified, uncapped = (sum(values) for values in zip(*funnels))
    booked = min(option.capacity, uncapped)
    retained = booked * (1 - refund_rate)
    gross = booked * option.price
    refunds = gross * refund_rate
    net = gross - refunds
    partner = net * option.partner_share
    processing = gross * option.processing_rate
    delivery = retained * option.delivery_per_retained
    acquisition = sum(channel.budget for channel in option.channels)
    fixed_acquisition = acquisition + option.fixed_cost
    contribution = net - partner - processing - delivery - fixed_acquisition
    margin = contribution / net if net else None
    net_per_booking = option.price * (1 - refund_rate)
    variable_margin = (
        net_per_booking * (1 - option.partner_share)
        - option.price * option.processing_rate
        - (1 - refund_rate) * option.delivery_per_retained
    )
    break_even = required_bookings(fixed_acquisition, variable_margin)
    hurdle = required_bookings(fixed_acquisition, variable_margin - net_per_booking * target_margin)
    gate = "Pass" if (
        retained >= option.minimum_retained and margin is not None and margin >= target_margin
    ) else "Hold"
    return Result(
        option.name, scenario.name, option.price, leads, applications, qualified,
        uncapped, booked, retained, gross, refunds, net, partner, processing, delivery,
        acquisition, option.fixed_cost, contribution, margin,
        acquisition / retained if retained else None, break_even, hurdle, gate,
    )


def benchmark_snapshot(path):
    with Path(path).open(newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    if not rows:
        raise ValueError("benchmark is empty")
    for row in rows:
        fee = float(row["fee"])
        require(fee, "advertised tuition", 1)
        if not row["source_url"].startswith("https://") or not row["fee_basis"]:
            raise ValueError("each benchmark needs a source and fee basis")
    india = [float(row["fee"]) for row in rows if row["currency"] == "INR"]
    return {"observations": len(rows), "inr_observations": len(india), "inr_low": min(india), "inr_high": max(india)}


def save_csv(path, records):
    rows = [asdict(record) for record in records]
    with Path(path).open("w", newline="", encoding="utf-8") as fd:
        writer = csv.DictWriter(fd, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=ROOT / "data/assumptions.json")
    parser.add_argument("--benchmark", type=Path, default=ROOT / "data/benchmark.csv")
    parser.add_argument("--output", type=Path, default=ROOT / "outputs")
    args = parser.parse_args()
    config, options, cases = load_config(args.config)
    results = [evaluate(option, case, config["target_margin"]) for option in options for case in cases]
    base = next(case for case in cases if case.name == config["base_case"])
    pilot = options[0]
    sensitivity = [
        evaluate(replace(pilot, price=price), replace(base, name=f"Pay × {factor:.2f}", pay_multiplier=factor),
                 config["target_margin"])
        for price in config["pilot_price_grid"]
        for factor in config["pilot_pay_grid"]
    ]
    args.output.mkdir(parents=True, exist_ok=True)
    save_csv(args.output / "scenario_results.csv", results)
    save_csv(args.output / "price_conversion_grid.csv", sensitivity)
    (args.output / "benchmark_summary.json").write_text(
        json.dumps(benchmark_snapshot(args.benchmark), indent=2) + "\n", encoding="utf-8"
    )
    for row in results:
        margin = "n/a" if row.margin is None else f"{row.margin:.1%}"
        print(f"{row.option:<24} {row.scenario:<8} {row.retained:5.1f} retained | "
              f"INR {row.contribution:>10,.0f} contribution | {margin:>6} | {row.gate}")


if __name__ == "__main__":
    main()
