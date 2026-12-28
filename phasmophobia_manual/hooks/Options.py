"""Manual option hooks; Phasmophobia options are defined in data/options.json."""
from typing import Any, Type
from Options import Option, OptionGroup, PerGameCommonOptions

def before_options_defined(options: dict[str, Type[Option[Any]]]) -> dict[str, Type[Option[Any]]]:
    return options

def after_options_defined(options: Type[PerGameCommonOptions]):
    pass

def before_option_groups_created(groups: dict[str, list[Type[Option[Any]]]]) -> dict[str, list[Type[Option[Any]]]]:
    return groups

def after_option_groups_created(groups: list[OptionGroup]) -> list[OptionGroup]:
    return groups
