from typing import Literal


Chapter = Literal[
    'prec',
    'episode',
    'g_asuivre',
    'asuivre',
    'g_doc',
    'doc',
    'g_debut',
    'g_fin',
]


credit_chapters: tuple[str] = (
    'g_debut',
    'g_fin',
    'g_asuivre',
    'g_doc'
)


main_chapters: tuple[str] = (
    'prec',
    'episode',
    'g_asuivre',
    'asuivre',
    'g_doc',
    'doc'
)


all_chapters: tuple[str] = (
    'episode',
    'prec',
    'asuivre',
    'g_asuivre',
    'g_doc',
    'g_debut',
    'g_fin',
    'doc',
)


non_credit_chapters: tuple[str] = (
    'episode',
    'prec',
    'asuivre',
    'doc'
)


all_unordered_chapters: tuple[str] = (
    'prec',
    'asuivre',
    'episode',
    'g_asuivre',
    'g_doc',
    'doc',
    'g_debut',
    'g_fin',
)
