from pathlib import Path
import re
from typing import OrderedDict

from .hash import calc_hash
from .directories import DIRECTORIES


_ordered_arg_keys: tuple[str] = (
    "preset",
    'TR0', 'TR1', 'TR2',
    'Rep0', 'Rep1', 'Rep2', 'RepChroma',
    'EdiMode',
    'ChromaEdi',
    'Sharpness',
    'SourceMatch',
    'EZDenoise',
    'EZKeepGrain',
    'NoisePreset',
    'Denoiser',
    'EdiThreads'
)



def _clean_str(line: str):
    cleaned: str = line
    for c in ('\\', '\"', ' ', '\r', '\n'):
        cleaned = cleaned.replace(c, '')
    return cleaned.strip()



def get_template_script(k_ep: str, k_ed: str) -> str:
    # Find AviSynth+ template. Priorities: edition, episode, global
    ep_db_dir: Path = DIRECTORIES.config / k_ep
    template_script: str = ''
    for script in (
        ep_db_dir / f"{k_ep}_{k_ed}_deint.avs",
        ep_db_dir / f"{k_ep}_deint.avs",
        DIRECTORIES.config / f"deint.avs"
    ):
        if script.is_file(follow_symlinks=True):
            template_script = script
            break

    if template_script == '':
        raise ValueError(f"No deinterlace script found for {k_ed}:{k_ep}")
    return template_script



def calc_deint_hash(args_dict: OrderedDict[str, str]) -> tuple[str, str]:
    """Returns hashcode and values for log"""
    qtgmc_arg_str: str = ", ".join([f"{k}={v}" for k, v in args_dict.items()])

    return calc_hash(qtgmc_arg_str), qtgmc_arg_str



def get_qtgmc_args(
    script_filepath: str
) -> OrderedDict[str, str]:

    # Open script filepath
    script: str = ""
    with open(script_filepath, mode='r') as f:
        for line in f.readlines():
            # Discard comments
            if search := re.search(re.compile(r"(.*)#.*"), line):
                script += search.group(1)
                continue
            script += line
    script = _clean_str(script)
    if (qtgmc_arg:= re.search(re.compile(r"QTGMC\(([^\)]+)\)"), _clean_str(script))):
        arguments: list[str] = qtgmc_arg.group(1).split(',')
    else:
        raise ValueError("QTGMC function not found in script")

    # get arguments
    qtgmc_args: dict[str, str] = {}
    for _arg in arguments:
        k_value = _arg.split('=')
        if len(k_value) != 2:
            raise ValueError(f"unrecognized argument format for QTGMC function")
        k, value = k_value
        qtgmc_args[k.strip()] = _clean_str(value)

    # Sort keys
    keys: list[str] = list([k for k in _ordered_arg_keys if k in qtgmc_args.keys()])
    keys.extend(list([k for k in qtgmc_args.keys() if k not in _ordered_arg_keys]))

    ordered_dict = OrderedDict()
    for k in keys:
        ordered_dict[k] = qtgmc_args[k]

    for k in ('aWarpSharp2'):
        if 'aWarpSharp2' in script:
            ordered_dict[k] = 'true'

    return ordered_dict
