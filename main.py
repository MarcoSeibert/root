from __future__ import (
    annotations,
)  # Kompatibilität mit Python < 3.14 (für KI-Assistenz-Umgebungen)

import json
import logging
import sys
from collections import deque
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from constants import (
    FactionId,
    GAME_SETUP,
    HOMELAND_NEEDS_BUILDING_SPOT,
    TIE_BREAK_FACTION,
    AUTOMATIC_RULER,
    FACTIONS_FILE,
    CAT_HOMELAND_COUNT,
)
from maps import MAPS, ClearingInfo, Map


def configure_logging(level: int = logging.INFO) -> None:
    """Konfiguriert den Logger."""
    logging.basicConfig(
        level=level,
        format="%(asctime)s | %(levelname)-8s | %(name)s: %(message)s",
        datefmt="%H:%M:%S",
        stream=sys.stdout,
    )


class Deck:
    """Repräsentiert ein Satz von Karten."""

    def __init__(self, name: str) -> None:
        self.name = name


@dataclass
class Faction:
    """Repräsentiert eine Fraktion.

    Attributes:
        id: Fraktions-ID.
        name_deu: Name der Fraktion auf Deutsch.
        name_eng: Name der Fraktion auf Englisch.
        number_of_warriors: Gesamtanzahl der Krieger.
        buildings: Art und Gesamtanzahl der Gebäude.
        tokens: Art und Gesamtanzahl der Plättchen.
        faction_cards: Karten dieser Fraktion, Schlüssel ist der Kartenname.
    """

    id: FactionId
    name_deu: str = ""
    name_eng: str = ""
    number_of_warriors: int = 0
    buildings: dict[str, int] = field(default_factory=dict)
    tokens: dict[str, int] = field(default_factory=dict)
    faction_cards: dict[str, dict] = field(default_factory=dict)

    @classmethod
    def from_dict(cls, d: dict) -> Faction:
        """Erzeugt eine Faction aus den JSON-Daten.

        Nur "id" ist Pflicht. Fehlende oder None-Werte werden durch Standardwerte ersetzt.

        Raises:
            ValueError: Falls ID unbekannt ist.
            KeyError: Falls keine ID gegeben wird.
        """
        return cls(
            id=FactionId(d["id"]),
            name_deu=d.get("name_deu", ""),
            name_eng=d.get("name_eng", ""),
            number_of_warriors=d.get("number_of_warriors", 0),
            buildings=d.get("buildings") or {},
            tokens=d.get("tokens") or {},
            faction_cards=d.get("faction_cards") or {},
        )

    @classmethod
    def list_from_data(cls, data: dict) -> list[Faction]:
        """Erzeugt aus bereits geladenen JSON-Daten die Liste aller Fraktionen."""
        return [cls.from_dict(f) for f in data["factions"]]

    @classmethod
    def all_from_file(cls, path: str | Path = FACTIONS_FILE) -> list[Faction]:
        """Liest eine JSON-Datei ein und gibt alle darin definierten Fraktionen zurück."""
        with open(path, encoding="utf-8") as file:
            return cls.list_from_data(json.load(file))

    @classmethod
    def find_by_name(cls, name: str, factions_list: list[Faction]) -> Faction:
        """Findet eine Fraktion mithilfe ihres Namens.

        Raises:
            ValueError: Falls die Fraktion nicht gefunden wird.
        """
        faction = next((f for f in factions_list if f.is_faction_matching(name)), None)
        if faction is None:
            raise ValueError(f"Unbekannte Fraktion: {name!r}")
        return faction

    def is_faction_matching(self, name: str) -> bool:
        """Überprüft die Fraktion mithilfe von ID oder deutschem oder englischem Namen."""
        n = name.lower()
        return bool(n) and any(n == s.lower() for s in (self.id, self.name_deu, self.name_eng))


@dataclass
class Player:
    """Repräsentiert einen Spieler.

    Attributes:
        name: Name des Spielers.
        faction: Gewählte Fraktion des Spielers.
        seat: Sitzreihenfolge des Spielers.
        score: Aktuelle Punktzahl des Spielers.
        warriors: Anzahl der Krieger im Vorrat.
        buildings: Art und Anzahl der Gebäude im Vorrat.
        tokens: Art und Anzahl der Plättchen im Vorrat.
    """

    name: str
    faction: Faction
    seat: int
    score: int = 0
    warriors: int = 0
    buildings: dict[str, int] = field(default_factory=dict)
    tokens: dict[str, int] = field(default_factory=dict)
    leader: str = ""
    vizier_columns: list[str] = field(default_factory=list)

    def set_start_supply(self) -> None:
        """Setzt den Vorrat des Spielers anhand der Fraktionswerte."""
        self.warriors = self.faction.number_of_warriors
        self.buildings = dict(self.faction.buildings)
        self.tokens = dict(self.faction.tokens)


@dataclass
class ClearingState:
    """Zeigt den veränderlichen Zustand der Lichtung im Spiel, im Gegensatz zu ClearingInfo für die
    statischen Kartendaten.

    Attributes:
        id: Numerische ID der Lichtung.
        board: Zustand des Spielbretts, zu dem diese Lichtung gehört.
        remaining_ruins: Anzahl der verbliebenen Ruinen.
        warriors: Anzahl der Krieger je Fraktion.
        tokens: Anzahl der Plättchen je Fraktion.
        buildings: Anzahl der Gebäude je Fraktion.
        ruin_items: Gegenstände, die unter den Ruinen vergraben sind.
    """

    id: int
    board: BoardState
    remaining_ruins: int = 0
    warriors: dict[FactionId, int] = field(default_factory=dict)
    tokens: dict[FactionId, dict[str, int]] = field(default_factory=dict)
    buildings: dict[FactionId, dict[str, int]] = field(default_factory=dict)
    ruin_items: dict[str, int] = field(default_factory=dict)

    @property
    def map_info(self) -> ClearingInfo:
        """Statische Daten der Lichtung."""
        return self.board.map.clearings[self.id]

    @property
    def suit(self) -> str:
        """Gemeinschaft (Farbe) der Lichtung."""
        return self.map_info.suit

    @property
    def spots(self) -> int:
        """Anzahl der Bauplätze der Lichtung."""
        return self.map_info.spots

    @property
    def initial_ruins(self) -> int:
        """Anzahl der Ruinen zu Spielbeginn."""
        return self.map_info.ruins

    @property
    def neighbor_ids(self) -> set[int]:
        """IDs aller über Wege direkt verbundenen Lichtungen."""
        return self.board.map.links[self.id]

    @property
    def river_neighbor_ids(self) -> set[int]:
        """IDs aller über den Fluss erreichbaren Nachbarlichtungen.

        Leer, wenn die Lichtung nicht am Fluss liegt.
        """
        return self.board.map.river.get(self.id, set())

    def add_warriors(self, faction: FactionId, amount: int) -> None:
        """Fügt eine Anzahl von Kriegern einer Fraktion zur Lichtung hinzu."""
        self.warriors[faction] = self.warriors.get(faction, 0) + amount

    def remove_warriors(self, faction: FactionId, amount: int) -> int:
        """Entfernt Krieger einer Fraktion von der Lichtung.

        Returns:
            Anzahl der tatsächlich entfernten Krieger (höchstens `amount`)."""
        current = self.warriors.get(faction, 0)
        removed = min(current, amount)
        self.warriors[faction] = current - removed
        return removed

    def add_building(self, faction: FactionId, building: str, amount: int = 1) -> None:
        """Fügt amount Gebäude des Typs building der Fraktion hinzu."""
        slot = self.buildings.setdefault(faction, {})
        slot[building] = slot.get(building, 0) + amount

    def free_spots(self) -> int:
        """Zählt die freien Bauplätze der Lichtung."""
        return (
            self.spots
            - self.remaining_ruins
            - sum(sum(b.values()) for b in self.buildings.values())
        )

    def remove_ruin(self) -> None:
        """Entfernt eine Ruine von der Lichtung.

        Raises:
            ValueError: Falls keine Ruine vorhanden ist.
        """
        if self.remaining_ruins <= 0:
            raise ValueError(f"Es gibt keine Ruine auf Lichtung {self.id}.")
        self.remaining_ruins -= 1

    def get_ruler(self) -> FactionId | None:
        """Findet den Herrscher der Lichtung.

        Es zählen Krieger und Gebäude. Die Fraktion AUTOMATIC_RULER herrscht immer, sobald sie ein
        Gebäude hier hat. Sonst gewinnt die stärkste Fraktion; bei Gleichstand herrscht
        TIE_BREAK_FACTION, falls sie daran beteiligt ist.
        """
        if sum(self.buildings.get(AUTOMATIC_RULER, {}).values()) > 0:
            return AUTOMATIC_RULER

        strength: dict[FactionId, int] = dict(self.warriors)
        for faction, buildings in self.buildings.items():
            strength[faction] = strength.get(faction, 0) + sum(buildings.values())

        strength = {fid: n for fid, n in strength.items() if n > 0}
        if not strength:
            return None

        best = max(strength.values())
        leaders = {fid for fid, n in strength.items() if n == best}
        if len(leaders) == 1:
            return next(iter(leaders))
        return TIE_BREAK_FACTION if TIE_BREAK_FACTION in leaders else None


@dataclass
class ForestState:
    """Repräsentiert den veränderlichen Zustand eines Waldes.

    Attributes:
        id: ID des Waldes.
        board: Zustand des Spielbretts, zu dem diese Lichtung gehört.
        warriors: Anzahl der Krieger je Fraktion.
    """

    id: str
    board: BoardState
    warriors: dict[FactionId, int] = field(default_factory=dict)

    @property
    def adjacent_clearing_ids(self) -> set[int]:
        """IDs aller angrenzenden Lichtungen."""
        return self.board.map.forest_links[self.id]

    def add_warriors(self, faction: FactionId, amount: int) -> None:
        """Fügt eine Anzahl von Kriegern einer Fraktion zum Wald hinzu."""
        self.warriors[faction] = self.warriors.get(faction, 0) + amount

    def remove_warriors(self, faction: FactionId, amount: int) -> int:
        """Entfernt Krieger einer Fraktion aus dem Wald.

        Returns:
            Anzahl der tatsächlich entfernten Krieger (höchstens `amount`)."""
        current = self.warriors.get(faction, 0)
        removed = min(current, amount)
        self.warriors[faction] = current - removed
        return removed


class BoardState:
    """Repräsentiert den veränderlichen Zustand des Spielbretts."""

    def __init__(self, root_map: Map) -> None:
        """Erzeugt ein Spielbrett mit leerem Anfangszustand für die gegebene Karte.

        Für jede Lichtung und jeden Wald der Karte wird ein eigenes Zustandsobjekt angelegt.
        Die Ruinen der Lichtungen werden mit den Werten der Karte initialisiert, alle übrigen
        Bestände (Krieger, Plättchen, Gebäude) sind zunächst leer.
        """
        self.map = root_map
        self.clearings = [
            ClearingState(id=cid, board=self, remaining_ruins=info.ruins)
            for cid, info in root_map.clearings.items()
        ]
        self.clearings_by_id = {c.id: c for c in self.clearings}

        self.forests = [ForestState(id=fid, board=self) for fid in root_map.forest_links]
        self.forests_by_id = {f.id: f for f in self.forests}

    def distances_from(self, start: int) -> dict[int, int]:
        """Berechnet die Entfernung von einer Lichtung zu allen erreichbaren Lichtungen.

        Die Entfernung ist die Mindestanzahl an Schritten über die Wege der Karte (Breitensuche).
        Flussverbindungen werden nicht berücksichtigt.
        """
        dist = {start: 0}
        queue = deque([start])
        while queue:
            cid = queue.popleft()
            for nb in self.map.links.get(cid, ()):
                if nb not in dist:
                    dist[nb] = dist[cid] + 1
                    queue.append(nb)
        return dist

    def homelands_available(self, enemy_homelands: set[int], faction: FactionId) -> set[int]:
        """Findet die IDs der möglichen Heimatlichtungen.

        Nur Fraktionen aus HOMELAND_NEEDS_BUILDING_SPOT müssen einen freien Bauplatz finden.
        """
        available = set(self.clearings_by_id) - enemy_homelands
        if faction not in HOMELAND_NEEDS_BUILDING_SPOT:
            return available
        return {cid for cid in available if self.clearings_by_id[cid].free_spots() >= 1}


class Game:
    """Steuert Aufbau und Ablauf einer Partie.

    Hält die Spieler, die gewählte Karte und das Deck sowie den Spielbrett-Zustand.
    Eingaben der Spieler laufen über `ask`, sodass sich die Abfrage in Tests durch eine eigene
    Funktion ersetzen lässt.

    Attributes:
        logger: Logger der Klasse.
        players: Alle Spieler, sortiert nach Sitzplatz.
        chosen_map: Gewählte Karte.
        chosen_deck: Gewählter Kartensatz.
        use_hirelings: Ob Heuerlinge verwendet werden.
        use_landmarks: Ob Wahrzeichen verwendet werden.
        use_bots: Ob Bots verwendet werden.
        ask: Funktion zur Abfrage von Eingaben (Standard: `input`).
        say: Funktion zur Ausgabe von Hinweisen an die Spieler (Standard: `print`).
        board_state: Veränderlicher Zustand des Spielbretts.
        homelands: Heimatlichtungen (IDs) je Fraktion; wird beim Aufbau gefüllt.
    """

    logger = logging.getLogger("game")

    def __init__(
        self,
        players: list[Player],
        chosen_map: Map,
        chosen_deck: Deck,
        use_hirelings: bool = False,
        use_landmarks: bool = False,
        use_bots: bool = False,
        ask: Callable[[str], str] = input,
        say: Callable[[str], None] = print,
    ) -> None:
        """Erzeugt eine Partie mit leerem Spielbrett.

        Die Spieler werden nach Sitzplatz sortiert. Der eigentliche Aufbau der Fraktionen erfolgt
        erst in `set_up`.

        Args:
            players: Teilnehmende Spieler.
            chosen_map: Gewählte Karte.
            chosen_deck: Gewählter Kartensatz.
            use_hirelings: Heuerlinge verwenden.
            use_landmarks: Wahrzeichen verwenden.
            use_bots: Bots verwenden.
            ask: Funktion, die einen Prompt entgegennimmt und die Eingabe als String zurückgibt.
            say: Funktion, die einen Hinweistext an die Spieler ausgibt.
        """
        self.players = sorted(players, key=lambda p: p.seat)
        self.chosen_map = chosen_map
        self.chosen_deck = chosen_deck
        self.use_hirelings = use_hirelings
        self.use_landmarks = use_landmarks
        self.use_bots = use_bots
        self.ask = ask
        self.say = say

        self.board_state = BoardState(chosen_map)
        self.homelands: dict[FactionId, set[int]] = {}

        self.logger.info("Spielstart.")

    def set_up(self) -> None:
        """Führt den Aufbau für alle Spieler in Sitzplatz-Reihenfolge durch.

        Raises:
            KeyError: Wenn für die Fraktion eines Spielers kein Aufbau implementiert ist.
        """
        setup_logger = logging.getLogger(GAME_SETUP)
        set_ups: dict[FactionId, Callable[[Player], None]] = {
            FactionId.CATS: self._set_up_cats,
            FactionId.BIRDS: self._set_up_birds,
        }
        for player in self.players:
            setup_logger.info(
                "Set-up für Spieler %s als '%s'.", player.name, player.faction.name_deu
            )
            set_ups[player.faction.id](player)
            setup_logger.info("Set-up für %s abgeschlossen.", player.name)

    def _ask_int(self, prompt: str, valid: set[int]) -> int:
        """Fragt so lange nach einer Zahl, bis eine gültige eingegeben wurde.

        Args:
            prompt: Angezeigte Frage.
            valid: Menge der erlaubten Werte.

        Returns:
            Die eingegebene, gültige Zahl.

        Raises:
            ValueError: Wenn `valid` leer ist.
        """
        if not valid:
            raise ValueError(f"Keine gültigen Optionen für {prompt!r}.")
        while True:
            raw = self.ask(f"{prompt} {sorted(valid)}: ").strip()
            try:
                value = int(raw)
            except ValueError:
                self.say(f"Wähle eine Nummer aus: {sorted(valid)}")
                continue
            if value in valid:
                return value
            self.say(f"{value} ist nicht gültig.")

    def _homeland_candidates(self, chosen: list[int], available: set[int]) -> set[int]:
        """Findet die Lichtungen, die als nächste Heimatlichtung der Katzen infrage kommen.

        Die erste Heimatlichtung ist frei wählbar, jede weitere muss an eine bereits gewählte
        angrenzen.

        Args:
            chosen: Bereits gewählte Heimatlichtungen.
            available: IDs aller grundsätzlich möglichen Heimatlichtungen.

        Returns:
            IDs der möglichen nächsten Heimatlichtungen.
        """
        options = available - set(chosen)
        if chosen:
            adjacent: set[int] = set()
            for cid in chosen:
                adjacent |= self.board_state.clearings_by_id[cid].neighbor_ids
            options &= adjacent
        return options

    def _can_complete_homelands(self, chosen: list[int], available: set[int]) -> bool:
        """Prüft, ob sich `chosen` zu allen Heimatlichtungen der Katzen ergänzen lässt.

        Args:
            chosen: Bereits gewählte Heimatlichtungen.
            available: IDs aller grundsätzlich möglichen Heimatlichtungen.

        Returns:
            True, wenn eine Folge gültiger Wahlen bis `CAT_HOMELAND_COUNT` existiert.
        """
        if len(chosen) == CAT_HOMELAND_COUNT:
            return True
        return any(
            self._can_complete_homelands(chosen + [cid], available)
            for cid in self._homeland_candidates(chosen, available)
        )

    def _ask_cat_homelands(self, player: Player) -> list[int]:
        """Lässt den Spieler drei zusammenhängende Heimatlichtungen wählen.

        Bereits gewählte und von anderen Fraktionen belegte Lichtungen stehen nicht zur Auswahl.
        Jede weitere Lichtung muss an eine bereits gewählte angrenzen. Angeboten werden nur
        Lichtungen, mit denen sich die Auswahl noch vollenden lässt, sodass es keine Sackgassen
        gibt.

        Args:
            player: Spieler, der wählt.

        Returns:
            IDs der drei gewählten Lichtungen.

        Raises:
            ValueError: Wenn sich keine drei zusammenhängenden Heimatlichtungen finden lassen.
        """
        available = self.board_state.homelands_available(
            self._enemy_homelands(player), player.faction.id
        )
        chosen: list[int] = []
        for i in range(1, CAT_HOMELAND_COUNT + 1):
            options = {
                cid
                for cid in self._homeland_candidates(chosen, available)
                if self._can_complete_homelands(chosen + [cid], available)
            }
            if not options:
                raise ValueError(
                    f"Keine {CAT_HOMELAND_COUNT} zusammenhängenden Heimatlichtungen verfügbar."
                )
            chosen.append(self._ask_int(f"Heimatlichtung {i}", options))
        return chosen

    def _enemy_homelands(self, player: Player) -> set[int]:
        """Sammelt die Heimatlichtungen aller anderen Fraktionen.

        Args:
            player: Spieler, dessen eigene Fraktion ausgenommen wird.

        Returns:
            IDs aller gegnerischen Heimatlichtungen.
        """
        enemy: set[int] = set()
        for fid, ids in self.homelands.items():
            if fid != player.faction.id:
                enemy |= ids
        return enemy

    def _set_up_cats(self, player: Player) -> None:
        """Baut die Katzen auf.

        Ablauf:
            1. Start-Vorrat setzen und drei Heimatlichtungen wählen.
            2. Krieger verteilen: 2 je Heimatlichtung, 1 auf jede andere.
            3. Festung auf einer Heimatlichtung platzieren, bevorzugt nicht angrenzend an
               gegnerische Heimatlichtungen.
            4. Je ein Gebäude pro Gebäudetyp auf verschiedenen Heimatlichtungen bauen.

        Args:
            player: Spieler der Katzen-Fraktion.

        Raises:
            ValueError: Wenn auf einer Lichtung kein Bauplatz frei ist.
        """
        logger = logging.getLogger(GAME_SETUP).getChild(player.faction.id)
        logger.debug("Set-up für Katzen gestartet.")
        player.set_start_supply()
        board = self.board_state

        # Wähle drei benachbarte Heimatlichtungen
        homelands = self._ask_cat_homelands(player)
        self.homelands[player.faction.id] = set(homelands)
        logger.debug("Heimatlichtungen gewählt: %s", homelands)

        # Platziere Krieger
        for clearing in board.clearings:
            amount = 2 if clearing.id in homelands else 1
            clearing.add_warriors(player.faction.id, amount)
            player.warriors -= amount
        logger.debug("Krieger platziert, %d Krieger noch im Vorrat.", player.warriors)

        # Platziere Festung
        keep_options = set(homelands)
        enemy_ids = self._enemy_homelands(player)
        if enemy_ids:
            enemy_adjacent: set[int] = set()
            for cid in enemy_ids:
                enemy_adjacent |= board.clearings_by_id[cid].neighbor_ids
            if keep_options - enemy_adjacent:
                keep_options -= enemy_adjacent
            else:
                logger.warning(
                    "Kein Platz für die Festung ohne angrenzende, gegnerische Heimatlichtung. Freie Platzwahl."
                )
        keep_id = self._ask_int("Lichtung für die Festung", keep_options)
        keep = board.clearings_by_id[keep_id]
        player.tokens["Festung"] -= 1
        keep.tokens.setdefault(player.faction.id, {})["Festung"] = 1
        logger.debug("Festung auf Lichtung %s", keep_id)

        # Platziere Gebäude
        used: set[int] = set()
        for building in player.faction.buildings:
            options = set(homelands) - used
            cid = self._ask_int(f"Wo soll {building} gebaut werden?", options)
            target = board.clearings_by_id[cid]
            if target.free_spots() < 1:
                raise ValueError(f"Lichtung {cid} hat keinen freien Bauplatz.")
            target.add_building(player.faction.id, building)
            player.buildings[building] -= 1
            used.add(cid)
            logger.debug("%s auf Lichtung %s gebaut.", building, cid)

        logger.debug(
            "Set-up fertig: %d Krieger, %s Gebäude, %s Plättchen im Vorrat.",
            player.warriors,
            player.buildings,
            player.tokens,
        )

    def _set_up_birds(self, player: Player) -> None:
        """Baut die Vögel auf.

        Ablauf:
            1. Start-Vorrat setzen und Heimatlichtung am Kartenrand wählen. Bevorzugt mit
               Mindestabstand 3 zu allen gegnerischen Heimatlichtungen, sonst zumindest nicht angrenzend,
               sonst freie Wahl.
            2. Dort ein Nest und 6 Krieger platzieren.
            3. Anführer wählen und dessen Wesire in die Spalten legen.

        Args:
            player: Spieler der Vogel-Fraktion.

        Raises:
            ValueError: Wenn auf der Heimatlichtung kein Bauplatz frei ist.
        """
        logger = logging.getLogger(GAME_SETUP).getChild(player.faction.id)
        player.set_start_supply()
        board = self.board_state

        # Wähle Heimatlichtung
        enemy_ids = self._enemy_homelands(player)
        options = board.homelands_available(enemy_ids, player.faction.id) & board.map.edge_clearings
        if enemy_ids:
            dist_by_enemy = {e: board.distances_from(e) for e in enemy_ids}
            enemy_adjacent: set[int] = set()
            for cid in enemy_ids:
                enemy_adjacent |= board.clearings_by_id[cid].neighbor_ids
            with_distance = {
                cid for cid in options if all(d[cid] >= 3 for d in dist_by_enemy.values())
            }
            if with_distance:
                options = with_distance
            elif options - enemy_adjacent:
                options -= enemy_adjacent
                logger.warning(
                    "Keine Heimatlichtung mit Abstand 3 möglich. Auswahl aus nicht-angrenzend."
                )
            else:
                logger.warning("Keine nicht-angrenze Heimatlichtung möglich. Freie Platzwahl")
        homeland_id = self._ask_int("Heimatlichtung", options)
        self.homelands[player.faction.id] = {homeland_id}
        logger.debug("Heimatlichtung gewählt: %s", homeland_id)

        # Baue Nest und platziere 6 Krieger
        homeland = board.clearings_by_id[homeland_id]
        if homeland.free_spots() < 1:
            raise ValueError(f"Lichtung {homeland_id} hat keinen freien Bauplatz.")
        homeland.add_building(player.faction.id, "Nest")
        player.buildings["Nest"] -= 1
        homeland.add_warriors(player.faction.id, 6)
        player.warriors -= 6
        logger.debug("Nest gebaut, %d Krieger noch im Vorrat.", player.warriors)

        # Wähle Anführer
        leaders = list(player.faction.faction_cards)
        logger.debug("Verfügbare Anführer: %s", leaders)
        index = self._ask_int("Anführer", set(range(1, len(leaders) + 1)))
        player.leader = leaders[index - 1]
        logger.debug("Anführer gewählt: %s", player.leader)

        # Wesire in die Leader-Spalten
        player.vizier_columns = list(player.faction.faction_cards[player.leader]["Wesir"])
        logger.debug("Wesire in Spalten: %s", player.vizier_columns)

        logger.debug(
            "Set-up fertig: %d Krieger, %s Gebäude im Vorrat. %s Anführer aktiv.",
            player.warriors,
            player.buildings,
            player.leader,
        )


if __name__ == "__main__":
    configure_logging(logging.DEBUG)
    factions = Faction.all_from_file()
    f1 = Faction.find_by_name("Cats", factions)  # User input
    f2 = Faction.find_by_name("Birds", factions)  # User input
    p1 = Player("Marco", f1, 1)  # User input
    p2 = Player("Mareike", f2, 2)  # User input
    g = Game([p1, p2], MAPS["autumn"], Deck("Base"))
    g.set_up()
