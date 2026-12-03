#!/usr/bin/env python3
"""Deterministic i18n compiler for Shattered Pixel Dungeon Bedrock Edition.

Parses all 9 upstream Java `.properties` localization bundles across `en`, `es`,
`pt`, and `fr` from `.cache/spd-upstream/core/src/main/assets/messages/`, merges
Bedrock mod-specific `mod.*` keys across all 4 locales, and deterministically
emits:
  - packages/shared/src/generated/locales.json
  - packages/shared/src/generated/locales.ts
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

BUNDLES: tuple[str, ...] = (
    "actors",
    "items",
    "journal",
    "levels",
    "misc",
    "plants",
    "scenes",
    "ui",
    "windows",
)

LOCALES: tuple[str, ...] = ("es", "en", "pt", "fr")

LOCALE_FILE_SUFFIX: dict[str, str] = {
    "en": "",
    "es": "_es",
    "pt": "_pt",
    "fr": "_fr",
}

LOCALE_NATIVE_NAMES: dict[str, str] = {
    "es": "Español",
    "en": "English",
    "pt": "Português",
    "fr": "Français",
}

# Custom Bedrock mod keys merged across all 4 locales (es, en, pt, fr).
CUSTOM_MOD_KEYS: dict[str, dict[str, str]] = {
    "es": {
        # Pitch-black Start / Title Screen
        "mod.title.name": "Shattered Pixel Dungeon",
        "mod.title.subtitle": "Edición Bedrock en Primera Persona",
        "mod.title.enter": "Entrar a la Mazmorra",
        "mod.title.language": "Idioma",
        "mod.title.settings": "Ajustes",
        "mod.title.journal": "Diario / Guía",
        "mod.title.rankings": "Clasificación",
        "mod.title.badges": "Insignias",
        "mod.title.about": "Acerca de / Créditos",
        "mod.title.click_hint": "Haz clic izquierdo en los botones frente a ti",
        # Language Selector
        "mod.lang.title": "Seleccionar Idioma",
        "mod.lang.prompt": "Elige el idioma de la interfaz, menús y registro de combate.",
        "mod.lang.current": "Idioma actual: {lang}",
        "mod.lang.name.es": "Español",
        "mod.lang.name.en": "English",
        "mod.lang.name.pt": "Português",
        "mod.lang.name.fr": "Français",
        "mod.lang.back": "Volver",
        # Hero Select (All 6 Classes)
        "mod.hero_select.title": "Elige a tu Héroe",
        "mod.hero_select.start": "Iniciar Aventura",
        "mod.hero_select.back": "Volver al Título",
        "mod.hero_select.starter_gear": "Equipo inicial",
        "mod.hero_select.warrior.name": "Guerrero",
        "mod.hero_select.warrior.desc": "Experto cuerpo a cuerpo con un Sello Roto que regenera escudo y mejora su armadura.",
        "mod.hero_select.warrior.gear": "Espada Corta Gastada, Sello Roto, 3 Piedras Arrojadizas",
        "mod.hero_select.mage.name": "Mago",
        "mod.hero_select.mage.desc": "Domina el poder arcano con un Bastón imbuido de Proyectiles Mágicos recargables.",
        "mod.hero_select.mage.gear": "Bastón de Mago (Proyectil Mágico)",
        "mod.hero_select.rogue.name": "Pícaro",
        "mod.hero_select.rogue.desc": "Maestro del sigilo y los ataques sorpresa gracias a su Capa de Sombras.",
        "mod.hero_select.rogue.gear": "Daga, Capa de Sombras, 3 Cuchillos Arrojadizos",
        "mod.hero_select.huntress.name": "Cazadora",
        "mod.hero_select.huntress.desc": "Arquera ágil que dispara flechas infinitas con su Arco Espiritual y aprovecha la hierba alta.",
        "mod.hero_select.huntress.gear": "Guantes, Arco Espiritual",
        "mod.hero_select.duelist.name": "Duelista",
        "mod.hero_select.duelist.desc": "Especialista en técnicas de armas cuerpo a cuerpo con embestidas y cargas tácticas.",
        "mod.hero_select.duelist.gear": "Estoque (Embestida), 3 Púas Arrojadizas",
        "mod.hero_select.cleric.name": "Clérigo",
        "mod.hero_select.cleric.desc": "Canaliza hechizos divinos con su Tomo Sagrado: Luz Guía, Arma Sagrada y Custodia Sagrada.",
        "mod.hero_select.cleric.gear": "Garrote, Tomo Sagrado",
        # Chasm Confirmation
        "mod.chasm.title": "Abismo",
        "mod.chasm.prompt": "¿Seguro que deseas saltar al abismo? Caerás al piso siguiente sufriendo daño y sangrado.",
        "mod.chasm.confirm": "Sí, sé lo que hago",
        "mod.chasm.cancel": "No, he cambiado de idea",
        "mod.chasm.guard_wait": "Espera un instante antes de confirmar...",
        # HUD Labels
        "mod.hud.hp": "PS",
        "mod.hud.shield": "Escudo",
        "mod.hud.exp": "EXP",
        "mod.hud.level": "Niv.",
        "mod.hud.depth": "Piso",
        "mod.hud.gold": "Oro",
        "mod.hud.danger": "Enemigos",
        "mod.hud.keys": "Llaves",
        "mod.hud.backpack": "Mochila",
        "mod.hud.wait": "Esperar",
        "mod.hud.search": "Buscar",
        "mod.hud.boss_enraged": "¡ENFURECIDO!",
        # Window Titles & Actions
        "mod.window.close": "Cerrar",
        "mod.window.confirm": "Confirmar",
        "mod.window.cancel": "Cancelar",
        "mod.window.info_mob": "Información del Enemigo",
        "mod.window.info_cell": "Examinar Casilla",
        "mod.window.bag": "Mochila",
        "mod.window.use_item": "Usar Objeto",
        "mod.window.hero": "Estado del Héroe",
        "mod.window.sad_ghost": "Fantasma Triste",
        "mod.window.quick_bar": "Accesos Rápidos",
        "mod.window.game_menu": "Menú de Juego",
        "mod.window.death": "Has Caído en la Mazmorra",
        "mod.window.attack": "Atacar",
        "mod.window.inspect": "Inspeccionar",
        "mod.window.resume": "Continuar",
        "mod.window.main_menu": "Menú Principal",
        "mod.window.new_run": "Nueva Partida",
        # Controls Hints
        "mod.controls.title": "Controles (Primera Persona por Turnos)",
        "mod.controls.move_8dir": "WASD + Diagonales (W+A, W+D, S+A, S+D): caminar 1 paso en 8 direcciones",
        "mod.controls.left_click_ui": "Clic izquierdo: pulsar botones 2D fijos en el mundo",
        "mod.controls.double_click_enemy": "Doble clic izquierdo en enemigo: fijar objetivo y atacar",
        "mod.controls.right_click_inspect": "Clic derecho: inspeccionar casilla o abrir mochila",
        "mod.controls.shift_wait": "Shift: esperar / descansar 1 turno",
        "mod.controls.space_search": "Espacio: examinar / doble toque para buscar secretos",
        "mod.controls.quickslots": "Teclas 1-6: usar ranuras rápidas",
        # Credits / About
        "mod.about.title": "Acerca de / Créditos",
        "mod.about.derivative_notice": "Obra derivada GPLv3 para Minecraft Bedrock. No afiliada ni respaldada por Shattered Pixel Dungeon ni Mojang.",
        "mod.about.license": "Licencia: GNU General Public License v3.0 (GPLv3)",
        "mod.about.spd_credit": "Shattered Pixel Dungeon por Evan Debenham (ShatteredPixel.com)",
        "mod.about.art_music_credit": "Arte y Audio: Aleksandar Komitov, Lumine Haaristo, PumpkinVolt, Celesti, Alastair Braun",
        "mod.about.pd_credit": "Basado en Pixel Dungeon por Watabou (Oleg Dolya), música de Cube Code, inspirado en Brogue",
        "mod.about.libgdx_credit": "libGDX, Edu García y Kevin MacMartin",
        "mod.about.translators_credit": "Traducido por voluntarios de la comunidad en Transifex",
        "mod.about.freesound_credit": "Efectos CC-BY/CC0 de freesound.org (JoelAudio, saturdaysoundguy, InspectorJ, Taira Komori, timmy h123 y otros)",
        "mod.about.back": "Volver",
    },
    "en": {
        # Pitch-black Start / Title Screen
        "mod.title.name": "Shattered Pixel Dungeon",
        "mod.title.subtitle": "First-Person Bedrock Edition",
        "mod.title.enter": "Enter the Dungeon",
        "mod.title.language": "Language",
        "mod.title.settings": "Settings",
        "mod.title.journal": "Journal / Guide",
        "mod.title.rankings": "Rankings",
        "mod.title.badges": "Badges",
        "mod.title.about": "About / Credits",
        "mod.title.click_hint": "Left-click the buttons in front of you to interact",
        # Language Selector
        "mod.lang.title": "Select Language",
        "mod.lang.prompt": "Choose the language for menus, HUD, and combat log.",
        "mod.lang.current": "Current language: {lang}",
        "mod.lang.name.es": "Español",
        "mod.lang.name.en": "English",
        "mod.lang.name.pt": "Português",
        "mod.lang.name.fr": "Français",
        "mod.lang.back": "Back",
        # Hero Select (All 6 Classes)
        "mod.hero_select.title": "Choose Your Hero",
        "mod.hero_select.start": "Start Run",
        "mod.hero_select.back": "Back to Title",
        "mod.hero_select.starter_gear": "Starter gear",
        "mod.hero_select.warrior.name": "Warrior",
        "mod.hero_select.warrior.desc": "Melee specialist carrying a Broken Seal that regenerates shielding and upgrades armor.",
        "mod.hero_select.warrior.gear": "Worn Shortsword, Broken Seal, 3 Throwing Stones",
        "mod.hero_select.mage.name": "Mage",
        "mod.hero_select.mage.desc": "Commands arcane power with a Mage's Staff imbued with rechargeable Magic Missiles.",
        "mod.hero_select.mage.gear": "Mage's Staff (Magic Missile)",
        "mod.hero_select.rogue.name": "Rogue",
        "mod.hero_select.rogue.desc": "Master of stealth and surprise strikes using the Cloak of Shadows.",
        "mod.hero_select.rogue.gear": "Dagger, Cloak of Shadows, 3 Throwing Knives",
        "mod.hero_select.huntress.name": "Huntress",
        "mod.hero_select.huntress.desc": "Agile archer firing infinite scaling arrows with her Spirit Bow and utilizing tall grass.",
        "mod.hero_select.huntress.gear": "Studded Gloves, Spirit Bow",
        "mod.hero_select.duelist.name": "Duelist",
        "mod.hero_select.duelist.desc": "Weapon technique master unleashing lunges and tactical weapon abilities with charges.",
        "mod.hero_select.duelist.gear": "Rapier (Lunge), 3 Throwing Spikes",
        "mod.hero_select.cleric.name": "Cleric",
        "mod.hero_select.cleric.desc": "Channels divine spells via the Holy Tome: Guiding Light, Holy Weapon, and Holy Ward.",
        "mod.hero_select.cleric.gear": "Cudgel, Holy Tome",
        # Chasm Confirmation
        "mod.chasm.title": "Chasm",
        "mod.chasm.prompt": "Do you really want to jump into the chasm? You will fall to the next floor and take heavy damage.",
        "mod.chasm.confirm": "Yes, I know what I'm doing",
        "mod.chasm.cancel": "No, I changed my mind",
        "mod.chasm.guard_wait": "Wait a moment before confirming...",
        # HUD Labels
        "mod.hud.hp": "HP",
        "mod.hud.shield": "Shield",
        "mod.hud.exp": "EXP",
        "mod.hud.level": "Lv.",
        "mod.hud.depth": "Depth",
        "mod.hud.gold": "Gold",
        "mod.hud.danger": "Enemies",
        "mod.hud.keys": "Keys",
        "mod.hud.backpack": "Backpack",
        "mod.hud.wait": "Wait",
        "mod.hud.search": "Search",
        "mod.hud.boss_enraged": "ENRAGED!",
        # Window Titles & Actions
        "mod.window.close": "Close",
        "mod.window.confirm": "Confirm",
        "mod.window.cancel": "Cancel",
        "mod.window.info_mob": "Enemy Info",
        "mod.window.info_cell": "Examine Tile",
        "mod.window.bag": "Backpack",
        "mod.window.use_item": "Use Item",
        "mod.window.hero": "Hero Status",
        "mod.window.sad_ghost": "Sad Ghost",
        "mod.window.quick_bar": "Quick Actions",
        "mod.window.game_menu": "Game Menu",
        "mod.window.death": "You Have Fallen",
        "mod.window.attack": "Attack",
        "mod.window.inspect": "Inspect",
        "mod.window.resume": "Resume",
        "mod.window.main_menu": "Main Menu",
        "mod.window.new_run": "New Run",
        # Controls Hints
        "mod.controls.title": "Controls (Turn-Based First-Person)",
        "mod.controls.move_8dir": "WASD + Diagonals (W+A, W+D, S+A, S+D): step 1 tile in 8 directions",
        "mod.controls.left_click_ui": "Left-click: press fixed world-space 2D UI buttons",
        "mod.controls.double_click_enemy": "Double left-click enemy: lock target and attack",
        "mod.controls.right_click_inspect": "Right-click: inspect tile or open backpack",
        "mod.controls.shift_wait": "Shift: wait / rest 1 turn",
        "mod.controls.space_search": "Space: examine / double-tap to search for secrets",
        "mod.controls.quickslots": "Keys 1-6: trigger quickslots",
        # Credits / About
        "mod.about.title": "About / Credits",
        "mod.about.derivative_notice": "GPLv3 derivative work for Minecraft Bedrock. Unaffiliated with and not endorsed by Shattered Pixel Dungeon or Mojang.",
        "mod.about.license": "License: GNU General Public License v3.0 (GPLv3)",
        "mod.about.spd_credit": "Shattered Pixel Dungeon by Evan Debenham (ShatteredPixel.com)",
        "mod.about.art_music_credit": "Art & Audio: Aleksandar Komitov, Lumine Haaristo, PumpkinVolt, Celesti, Alastair Braun",
        "mod.about.pd_credit": "Based on Pixel Dungeon by Watabou (Oleg Dolya), music by Cube Code, inspired by Brogue",
        "mod.about.libgdx_credit": "libGDX, Edu García, and Kevin MacMartin",
        "mod.about.translators_credit": "Community-translated via Transifex volunteer translators",
        "mod.about.freesound_credit": "CC-BY/CC0 SFX from freesound.org (JoelAudio, saturdaysoundguy, InspectorJ, Taira Komori, timmy h123, and others)",
        "mod.about.back": "Back",
    },
    "pt": {
        # Pitch-black Start / Title Screen
        "mod.title.name": "Shattered Pixel Dungeon",
        "mod.title.subtitle": "Edição Bedrock em Primeira Pessoa",
        "mod.title.enter": "Entrar na Masmorra",
        "mod.title.language": "Idioma",
        "mod.title.settings": "Configurações",
        "mod.title.journal": "Diário / Guia",
        "mod.title.rankings": "Classificações",
        "mod.title.badges": "Emblemas",
        "mod.title.about": "Sobre / Créditos",
        "mod.title.click_hint": "Clique com o botão esquerdo nos botões à sua frente",
        # Language Selector
        "mod.lang.title": "Selecionar Idioma",
        "mod.lang.prompt": "Escolha o idioma dos menus, HUD e registro de combate.",
        "mod.lang.current": "Idioma atual: {lang}",
        "mod.lang.name.es": "Español",
        "mod.lang.name.en": "English",
        "mod.lang.name.pt": "Português",
        "mod.lang.name.fr": "Français",
        "mod.lang.back": "Voltar",
        # Hero Select (All 6 Classes)
        "mod.hero_select.title": "Escolha seu Herói",
        "mod.hero_select.start": "Iniciar Partida",
        "mod.hero_select.back": "Voltar ao Título",
        "mod.hero_select.starter_gear": "Equipamento inicial",
        "mod.hero_select.warrior.name": "Guerreiro",
        "mod.hero_select.warrior.desc": "Especialista em combate corpo a corpo com um Selo Quebrado que regenera escudo e aprimora armaduras.",
        "mod.hero_select.warrior.gear": "Espada Curta Gasta, Selo Quebrado, 3 Pedras de Arremesso",
        "mod.hero_select.mage.name": "Mago",
        "mod.hero_select.mage.desc": "Controla magia arcana com um Cajado imbuído de Mísseis Mágicos recarregáveis.",
        "mod.hero_select.mage.gear": "Cajado de Mago (Míssil Mágico)",
        "mod.hero_select.rogue.name": "Ladino",
        "mod.hero_select.rogue.desc": "Mestre da furtividade e dos ataques surpresa graças ao seu Manto das Sombras.",
        "mod.hero_select.rogue.gear": "Adaga, Manto das Sombras, 3 Facas de Arremesso",
        "mod.hero_select.huntress.name": "Caçadora",
        "mod.hero_select.huntress.desc": "Arqueira ágil que dispara flechas infinitas com seu Arco Espiritual e aproveita a grama alta.",
        "mod.hero_select.huntress.gear": "Luvas, Arco Espiritual",
        "mod.hero_select.duelist.name": "Duelista",
        "mod.hero_select.duelist.desc": "Mestra em técnicas de armas corpo a corpo com investidas e habilidades táticas.",
        "mod.hero_select.duelist.gear": "Florete (Investida), 3 Espinhos de Arremesso",
        "mod.hero_select.cleric.name": "Clérigo",
        "mod.hero_select.cleric.desc": "Canaliza magias divinas com o Tomo Sagrado: Luz Guia, Arma Sagrada e Proteção Sagrada.",
        "mod.hero_select.cleric.gear": "Porrete, Tomo Sagrado",
        # Chasm Confirmation
        "mod.chasm.title": "Abismo",
        "mod.chasm.prompt": "Tem certeza de que deseja pular no abismo? Você cairá no próximo andar sofrendo dano grave.",
        "mod.chasm.confirm": "Sim, eu sei o que estou fazendo",
        "mod.chasm.cancel": "Não, mudei de ideia",
        "mod.chasm.guard_wait": "Aguarde um momento antes de confirmar...",
        # HUD Labels
        "mod.hud.hp": "PV",
        "mod.hud.shield": "Escudo",
        "mod.hud.exp": "EXP",
        "mod.hud.level": "Nv.",
        "mod.hud.depth": "Andar",
        "mod.hud.gold": "Ouro",
        "mod.hud.danger": "Inimigos",
        "mod.hud.keys": "Chaves",
        "mod.hud.backpack": "Mochila",
        "mod.hud.wait": "Esperar",
        "mod.hud.search": "Procurar",
        "mod.hud.boss_enraged": "ENFURECIDO!",
        # Window Titles & Actions
        "mod.window.close": "Fechar",
        "mod.window.confirm": "Confirmar",
        "mod.window.cancel": "Cancelar",
        "mod.window.info_mob": "Informações do Inimigo",
        "mod.window.info_cell": "Examinar Espaço",
        "mod.window.bag": "Mochila",
        "mod.window.use_item": "Usar Item",
        "mod.window.hero": "Status do Herói",
        "mod.window.sad_ghost": "Fantasma Triste",
        "mod.window.quick_bar": "Atalhos Rápidos",
        "mod.window.game_menu": "Menu de Jogo",
        "mod.window.death": "Você Caiu na Masmorra",
        "mod.window.attack": "Atacar",
        "mod.window.inspect": "Inspecionar",
        "mod.window.resume": "Continuar",
        "mod.window.main_menu": "Menu Principal",
        "mod.window.new_run": "Nova Partida",
        # Controls Hints
        "mod.controls.title": "Controles (Primeira Pessoa por Turnos)",
        "mod.controls.move_8dir": "WASD + Diagonais (W+A, W+D, S+A, S+D): andar 1 casa em 8 direções",
        "mod.controls.left_click_ui": "Clique esquerdo: interagir com botões 2D fixos no mundo",
        "mod.controls.double_click_enemy": "Duplo clique esquerdo no inimigo: mirar e atacar",
        "mod.controls.right_click_inspect": "Clique direito: inspecionar casa ou abrir mochila",
        "mod.controls.shift_wait": "Shift: esperar / descansar 1 turno",
        "mod.controls.space_search": "Espaço: examinar / duplo toque para procurar segredos",
        "mod.controls.quickslots": "Teclas 1-6: usar espaços rápidos",
        # Credits / About
        "mod.about.title": "Sobre / Créditos",
        "mod.about.derivative_notice": "Obra derivada GPLv3 para Minecraft Bedrock. Não afiliada nem endossada por Shattered Pixel Dungeon ou Mojang.",
        "mod.about.license": "Licença: GNU General Public License v3.0 (GPLv3)",
        "mod.about.spd_credit": "Shattered Pixel Dungeon por Evan Debenham (ShatteredPixel.com)",
        "mod.about.art_music_credit": "Arte e Áudio: Aleksandar Komitov, Lumine Haaristo, PumpkinVolt, Celesti, Alastair Braun",
        "mod.about.pd_credit": "Baseado em Pixel Dungeon por Watabou (Oleg Dolya), música de Cube Code, inspirado em Brogue",
        "mod.about.libgdx_credit": "libGDX, Edu García e Kevin MacMartin",
        "mod.about.translators_credit": "Traduzido por voluntários da comunidade no Transifex",
        "mod.about.freesound_credit": "Efeitos CC-BY/CC0 do freesound.org (JoelAudio, saturdaysoundguy, InspectorJ, Taira Komori, timmy h123 e outros)",
        "mod.about.back": "Voltar",
    },
    "fr": {
        # Pitch-black Start / Title Screen
        "mod.title.name": "Shattered Pixel Dungeon",
        "mod.title.subtitle": "Édition Bedrock à la Première Personne",
        "mod.title.enter": "Entrer dans le Donjon",
        "mod.title.language": "Langue",
        "mod.title.settings": "Paramètres",
        "mod.title.journal": "Journal / Guide",
        "mod.title.rankings": "Classements",
        "mod.title.badges": "Badges",
        "mod.title.about": "À propos / Crédits",
        "mod.title.click_hint": "Clic gauche sur les boutons devant vous pour interagir",
        # Language Selector
        "mod.lang.title": "Choisir la Langue",
        "mod.lang.prompt": "Sélectionnez la langue des menus, de l'interface et du journal de combat.",
        "mod.lang.current": "Langue actuelle : {lang}",
        "mod.lang.name.es": "Español",
        "mod.lang.name.en": "English",
        "mod.lang.name.pt": "Português",
        "mod.lang.name.fr": "Français",
        "mod.lang.back": "Retour",
        # Hero Select (All 6 Classes)
        "mod.hero_select.title": "Choisissez votre Héros",
        "mod.hero_select.start": "Lancer la Partie",
        "mod.hero_select.back": "Retour au Titre",
        "mod.hero_select.starter_gear": "Équipement de départ",
        "mod.hero_select.warrior.name": "Guerrier",
        "mod.hero_select.warrior.desc": "Spécialiste du corps à corps doté d'un Sceau Brisé qui régénère un bouclier et améliore l'armure.",
        "mod.hero_select.warrior.gear": "Épée Courte Usée, Sceau Brisé, 3 Pierres de Jet",
        "mod.hero_select.mage.name": "Mage",
        "mod.hero_select.mage.desc": "Maîtrise la magie grâce à son Bâton imprégné de Projectiles Magiques rechargeables.",
        "mod.hero_select.mage.gear": "Bâton de Mage (Projectile Magique)",
        "mod.hero_select.rogue.name": "Voleur",
        "mod.hero_select.rogue.desc": "Maître de la furtivité et des attaques surprises grâce à sa Cape d'Ombres.",
        "mod.hero_select.rogue.gear": "Dague, Cape d'Ombres, 3 Couteaux de Jet",
        "mod.hero_select.huntress.name": "Chasseresse",
        "mod.hero_select.huntress.desc": "Archère agile tirant des flèches infinies avec son Arc Spirituel et tirant parti des hautes herbes.",
        "mod.hero_select.huntress.gear": "Gants, Arc Spirituel",
        "mod.hero_select.duelist.name": "Duelliste",
        "mod.hero_select.duelist.desc": "Experte en techniques d'armes avec fentes et capacités tactiques à charges.",
        "mod.hero_select.duelist.gear": "Rapière (Fente), 3 Pointes de Jet",
        "mod.hero_select.cleric.name": "Clerc",
        "mod.hero_select.cleric.desc": "Canalise des sorts divins avec son Tome Sacré : Lumière Guide, Arme Sacrée et Garde Sacrée.",
        "mod.hero_select.cleric.gear": "Gourdin, Tome Sacré",
        # Chasm Confirmation
        "mod.chasm.title": "Gouffre",
        "mod.chasm.prompt": "Voulez-vous vraiment sauter dans le gouffre ? Vous tomberez à l'étage suivant en subissant des dégâts.",
        "mod.chasm.confirm": "Oui, je sais ce que je fais",
        "mod.chasm.cancel": "Non, j'ai changé d'avis",
        "mod.chasm.guard_wait": "Patientez un instant avant de confirmer...",
        # HUD Labels
        "mod.hud.hp": "PV",
        "mod.hud.shield": "Bouclier",
        "mod.hud.exp": "EXP",
        "mod.hud.level": "Niv.",
        "mod.hud.depth": "Étage",
        "mod.hud.gold": "Or",
        "mod.hud.danger": "Ennemis",
        "mod.hud.keys": "Clés",
        "mod.hud.backpack": "Sac",
        "mod.hud.wait": "Attendre",
        "mod.hud.search": "Chercher",
        "mod.hud.boss_enraged": "ENRAGÉ !",
        # Window Titles & Actions
        "mod.window.close": "Fermer",
        "mod.window.confirm": "Confirmer",
        "mod.window.cancel": "Annuler",
        "mod.window.info_mob": "Infos Ennemi",
        "mod.window.info_cell": "Examiner la Case",
        "mod.window.bag": "Sac à Dos",
        "mod.window.use_item": "Utiliser l'Objet",
        "mod.window.hero": "État du Héros",
        "mod.window.sad_ghost": "Fantôme Triste",
        "mod.window.quick_bar": "Accès Rapides",
        "mod.window.game_menu": "Menu du Jeu",
        "mod.window.death": "Vous Avez Péri",
        "mod.window.attack": "Attaquer",
        "mod.window.inspect": "Inspecter",
        "mod.window.resume": "Reprendre",
        "mod.window.main_menu": "Menu Principal",
        "mod.window.new_run": "Nouvelle Partie",
        # Controls Hints
        "mod.controls.title": "Commandes (Première Personne au Tour par Tour)",
        "mod.controls.move_8dir": "WASD + Diagonales (W+A, W+D, S+A, S+D) : avancer d'1 case en 8 directions",
        "mod.controls.left_click_ui": "Clic gauche : activer les boutons 2D fixes dans le monde",
        "mod.controls.double_click_enemy": "Double clic gauche sur ennemi : cibler et attaquer",
        "mod.controls.right_click_inspect": "Clic droit : inspecter une case ou ouvrir le sac",
        "mod.controls.shift_wait": "Shift : attendre / se reposer 1 tour",
        "mod.controls.space_search": "Espace : examiner / double appui pour chercher des secrets",
        "mod.controls.quickslots": "Touches 1-6 : utiliser les raccourcis",
        # Credits / About
        "mod.about.title": "À propos / Crédits",
        "mod.about.derivative_notice": "Œuvre dérivée GPLv3 pour Minecraft Bedrock. Non affiliée ni approuvée par Shattered Pixel Dungeon ou Mojang.",
        "mod.about.license": "Licence : GNU General Public License v3.0 (GPLv3)",
        "mod.about.spd_credit": "Shattered Pixel Dungeon par Evan Debenham (ShatteredPixel.com)",
        "mod.about.art_music_credit": "Art & Audio : Aleksandar Komitov, Lumine Haaristo, PumpkinVolt, Celesti, Alastair Braun",
        "mod.about.pd_credit": "Basé sur Pixel Dungeon par Watabou (Oleg Dolya), musique par Cube Code, inspiré de Brogue",
        "mod.about.libgdx_credit": "libGDX, Edu García et Kevin MacMartin",
        "mod.about.translators_credit": "Traduit par les bénévoles de la communauté sur Transifex",
        "mod.about.freesound_credit": "Effets CC-BY/CC0 de freesound.org (JoelAudio, saturdaysoundguy, InspectorJ, Taira Komori, timmy h123 et autres)",
        "mod.about.back": "Retour",
    },
}


def repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def decode_properties_escapes(raw: str) -> str:
    """Decode standard Java `.properties` backslash escape sequences."""
    out: list[str] = []
    i = 0
    n = len(raw)
    while i < n:
        ch = raw[i]
        if ch != "\\":
            out.append(ch)
            i += 1
            continue
        i += 1
        if i >= n:
            out.append("\\")
            break
        esc = raw[i]
        if esc == "n":
            out.append("\n")
            i += 1
        elif esc == "t":
            out.append("\t")
            i += 1
        elif esc == "r":
            out.append("\r")
            i += 1
        elif esc == "f":
            out.append("\f")
            i += 1
        elif esc == "\\":
            out.append("\\")
            i += 1
        elif esc == "'":
            out.append("'")
            i += 1
        elif esc == '"':
            out.append('"')
            i += 1
        elif esc == "u" and i + 5 <= n:
            hex_digits = raw[i + 1 : i + 5]
            try:
                out.append(chr(int(hex_digits, 16)))
                i += 5
            except ValueError:
                out.append("\\u")
                i += 1
        else:
            # Per java.util.Properties spec, unrecognized `\X` evaluates to `X`.
            out.append(esc)
            i += 1
    return "".join(out)


def has_unescaped_trailing_backslash(line: str) -> bool:
    count = 0
    idx = len(line) - 1
    while idx >= 0 and line[idx] == "\\":
        count += 1
        idx -= 1
    return (count % 2) == 1


def parse_properties_text(text: str) -> dict[str, str]:
    """Parse Java `.properties` text faithfully (comments, continuations, =/: separators, escapes)."""
    entries: dict[str, str] = {}
    raw_lines = text.splitlines()

    # Merge logical lines joined by unescaped trailing backslashes.
    logical_lines: list[str] = []
    idx = 0
    total = len(raw_lines)
    while idx < total:
        line = raw_lines[idx]
        stripped_lead = line.lstrip(" \t\f")
        if not stripped_lead or stripped_lead[0] in ("#", "!"):
            idx += 1
            continue

        buf = stripped_lead
        while has_unescaped_trailing_backslash(buf) and idx + 1 < total:
            buf = buf[:-1]
            idx += 1
            buf += raw_lines[idx].lstrip(" \t\f")
        logical_lines.append(buf)
        idx += 1

    for line in logical_lines:
        # Find separator (`=`, `:`, or whitespace), ignoring escaped separators in keys.
        n = len(line)
        i = 0
        key_chars: list[str] = []
        while i < n:
            ch = line[i]
            if ch == "\\" and i + 1 < n:
                key_chars.append(ch)
                key_chars.append(line[i + 1])
                i += 2
                continue
            if ch in ("=", ":", " ", "\t", "\f"):
                break
            key_chars.append(ch)
            i += 1

        # Skip whitespace before optional `=` or `:`, then skip leading [ \t\f] after separator.
        while i < n and line[i] in (" ", "\t", "\f"):
            i += 1
        if i < n and line[i] in ("=", ":"):
            i += 1
            while i < n and line[i] in (" ", "\t", "\f"):
                i += 1

        key = decode_properties_escapes("".join(key_chars)).lower()
        value = decode_properties_escapes(line[i:])
        entries[key] = value

    return entries


def read_properties_file(path: Path) -> dict[str, str]:
    raw_bytes = path.read_bytes()
    try:
        text = raw_bytes.decode("utf-8")
    except UnicodeDecodeError:
        text = raw_bytes.decode("iso-8859-1")
    if text.startswith("\ufeff"):
        text = text[1:]
    return parse_properties_text(text)


def compile_locales(
    upstream_dir: Path,
) -> tuple[dict[str, dict[str, str]], dict[str, dict[str, int]]]:
    messages_root = upstream_dir / "core" / "src" / "main" / "assets" / "messages"
    if not messages_root.is_dir():
        raise FileNotFoundError(
            f"Upstream messages directory not found: {messages_root}. "
            "Run `python3 tools/asset-pipeline/fetch_spd_assets.py` first."
        )

    # Sanity-check custom mod key parity across all 4 locales.
    en_mod_keys = set(CUSTOM_MOD_KEYS["en"].keys())
    for locale in LOCALES:
        loc_keys = set(CUSTOM_MOD_KEYS[locale].keys())
        if loc_keys != en_mod_keys:
            missing = sorted(en_mod_keys - loc_keys)
            extra = sorted(loc_keys - en_mod_keys)
            raise ValueError(
                f"Custom mod.* key parity mismatch for locale {locale!r}: "
                f"missing={missing}, extra={extra}"
            )

    compiled: dict[str, dict[str, str]] = {}
    stats: dict[str, dict[str, int]] = {}

    for locale in LOCALES:
        suffix = LOCALE_FILE_SUFFIX[locale]
        merged: dict[str, str] = {}
        upstream_count = 0

        for bundle in BUNDLES:
            prop_path = messages_root / bundle / f"{bundle}{suffix}.properties"
            if not prop_path.is_file():
                raise FileNotFoundError(f"Missing upstream properties file: {prop_path}")
            parsed = read_properties_file(prop_path)
            for key, val in parsed.items():
                if key in merged:
                    raise ValueError(
                        f"Duplicate localization key {key!r} in locale {locale!r} bundle {bundle!r}"
                    )
                merged[key] = val
            upstream_count += len(parsed)

        custom_count = 0
        for key, val in CUSTOM_MOD_KEYS[locale].items():
            norm_key = key.lower()
            if norm_key in merged:
                raise ValueError(
                    f"Custom mod key {norm_key!r} collides with upstream key in locale {locale!r}"
                )
            merged[norm_key] = val
            custom_count += 1

        # Deterministic sorted key ordering.
        compiled[locale] = {k: merged[k] for k in sorted(merged.keys())}
        stats[locale] = {
            "upstream": upstream_count,
            "custom": custom_count,
            "total": len(compiled[locale]),
        }

    return compiled, stats


def write_outputs(
    compiled: dict[str, dict[str, str]],
    stats: dict[str, dict[str, int]],
    out_dir: Path,
) -> tuple[Path, Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    json_path = out_dir / "locales.json"
    ts_path = out_dir / "locales.ts"

    # Ordered locale keys in deterministic LOCALES order, with sorted inner keys.
    ordered_payload = {locale: compiled[locale] for locale in LOCALES}
    json_content = (
        json.dumps(ordered_payload, ensure_ascii=False, separators=(",", ":")) + "\n"
    )
    json_path.write_text(json_content, encoding="utf-8", newline="\n")

    ordered_stats = {locale: stats[locale] for locale in LOCALES}
    raw_entries = []
    for locale in LOCALES:
        # Store each complete locale (5,088 keys, zero cuts) as a compact JSON string parsed lazily
        # on first access so QuickJS only allocates the active locale in RAM at world startup.
        per_locale_json = json.dumps(compiled[locale], ensure_ascii=False, separators=(",", ":"))
        raw_entries.append(f"  {json.dumps(locale)}: {json.dumps(per_locale_json, ensure_ascii=False)}")
    raw_map_ts = "{\n" + ",\n".join(raw_entries) + "\n}"

    ts_content = (
        "// AUTO-GENERATED BY tools/asset-pipeline/build_i18n.py — DO NOT EDIT MANUALLY.\n"
        "// Source: Shattered Pixel Dungeon v4.0.3 (0fbf411d7e785c4cd99e2459d5361e2c534d65f6) + custom mod.* keys.\n\n"
        "import type { LocaleCode } from '../contracts.ts';\n\n"
        "export interface LocaleBundleStats {\n"
        "  readonly upstream: number;\n"
        "  readonly custom: number;\n"
        "  readonly total: number;\n"
        "}\n\n"
        f"const RAW_LOCALE_JSON: Readonly<Record<LocaleCode, string>> = {raw_map_ts};\n\n"
        "const PARSED_CACHE: Partial<Record<LocaleCode, Readonly<Record<string, string>>>> = {};\n\n"
        "function loadLocaleBundle(locale: LocaleCode): Readonly<Record<string, string>> {\n"
        "  let cached = PARSED_CACHE[locale];\n"
        "  if (cached === undefined) {\n"
        "    cached = JSON.parse(RAW_LOCALE_JSON[locale]) as Readonly<Record<string, string>>;\n"
        "    PARSED_CACHE[locale] = cached;\n"
        "  }\n"
        "  return cached;\n"
        "}\n\n"
        "const lazyBundles = {} as Record<LocaleCode, Readonly<Record<string, string>>>;\n"
        "for (const loc of ['es', 'en', 'pt', 'fr'] as const) {\n"
        "  Object.defineProperty(lazyBundles, loc, {\n"
        "    enumerable: true,\n"
        "    configurable: false,\n"
        "    get(): Readonly<Record<string, string>> {\n"
        "      return loadLocaleBundle(loc);\n"
        "    },\n"
        "  });\n"
        "}\n\n"
        "export const LOCALE_BUNDLES: Readonly<Record<LocaleCode, Readonly<Record<string, string>>>> =\n"
        "  lazyBundles;\n\n"
        "export const LOCALE_NATIVE_NAMES: Readonly<Record<LocaleCode, string>> = "
        + json.dumps(LOCALE_NATIVE_NAMES, ensure_ascii=False, indent=2)
        + ";\n\n"
        "export const LOCALE_STATS: Readonly<Record<LocaleCode, LocaleBundleStats>> = "
        + json.dumps(ordered_stats, ensure_ascii=False, indent=2)
        + ";\n"
    )
    ts_path.write_text(ts_content, encoding="utf-8", newline="\n")
    return json_path, ts_path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Compile upstream SPD .properties bundles + mod.* keys to JSON and TypeScript."
    )
    parser.add_argument(
        "--upstream-dir",
        type=Path,
        default=repo_root() / ".cache" / "spd-upstream",
        help="Path to cached SPD upstream checkout.",
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=repo_root() / "packages" / "shared" / "src" / "generated",
        help="Output directory for generated locales.json and locales.ts.",
    )
    args = parser.parse_args(argv)

    try:
        compiled, stats = compile_locales(args.upstream_dir.resolve())
        json_path, ts_path = write_outputs(compiled, stats, args.out_dir.resolve())
    except Exception as exc:
        print(f"[build_i18n] Error: {exc}", file=sys.stderr)
        return 1

    summary = ", ".join(
        f"{loc}={stats[loc]['total']} ({stats[loc]['upstream']} upstream + {stats[loc]['custom']} custom)"
        for loc in LOCALES
    )
    print(f"[build_i18n] Generated {json_path} ({json_path.stat().st_size:,} bytes) and {ts_path}")
    print(f"[build_i18n] Key counts: {summary}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
