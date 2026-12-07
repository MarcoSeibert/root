from __future__ import (
    annotations,
)  # Kompatibilität mit Python < 3.14 (für KI-Assistenz-Umgebungen)

import enum
import json
import logging
import sys
from collections import deque
from collections.abc import Callable
from dataclasses import dataclass, field

from Constants import GAME_SETUP
from Maps import MAPS, ClearingInfo, Map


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


class FactionId(enum.StrEnum):
    """Zählt alle Fraktionen auf."""

    CATS = "cats"
    BIRDS = "birds"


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
    def all_from_file(cls, path: str = "Factions.json") -> list[Faction]:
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
        return bool(n) and any(
            n == s.lower() for s in (self.id, self.name_deu, self.name_eng)
        )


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
            raise ValueError(f"Clearing {self.id} has no ruin left to remove.")
        self.remaining_ruins -= 1

    def get_ruler(self) -> None:
        print(self.id)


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
        """IDs aller angrenzended Lichtungen."""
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

        self.forests = [
            ForestState(id=fid, board=self) for fid in root_map.forest_links
        ]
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

    def homelands_available(self, enemy_homelands: set[int]) -> set[int]:
        """Findet die IDs der möglichen Heimatländer."""
        available = set(self.clearings_by_id) - enemy_homelands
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
        board_state: Veränderlicher Zustand des Spielbretts.
        homelands: Heimat-Lichtungen (IDs) je Fraktion; wird beim Aufbau gefüllt.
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
        """
        self.players = sorted(players, key=lambda p: p.seat)
        self.chosen_map = chosen_map
        self.chosen_deck = chosen_deck
        self.use_hirelings = use_hirelings
        self.use_landmarks = use_landmarks
        self.use_bots = use_bots
        self.ask = ask

        self.board_state = BoardState(chosen_map)
        self.homelands: dict[FactionId, set[int]] = {}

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
                "Setting up player %s as %s", player.name, player.faction.name_eng
            )
            set_ups[player.faction.id](player)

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
            raise ValueError(f"No valid options for {prompt!r}")
        while True:
            raw = self.ask(f"{prompt} {sorted(valid)}: ").strip()
            try:
                value = int(raw)
            except ValueError:
                print(f"Choose a number from: {sorted(valid)}")
                continue
            if value in valid:
                return value
            print(f"{value} is not valid.")

    def _is_connected_trio(self, ids: list[int]) -> bool:
        """Prüft, ob jede der Lichtungen an mindestens eine andere angrenzt.

        Bei drei Lichtungen bedeutet das, dass sie zusammenhängend sind.

        Args:
            ids: IDs der zu prüfenden Lichtungen.

        Returns:
            True, wenn jede Lichtung mindestens einen Nachbarn in `ids` hat.
        """
        by_id = self.board_state.clearings_by_id
        for cid in ids:
            others = set(ids) - {cid}
            if not by_id[cid].neighbor_ids & others:
                return False
        return True

    def _ask_homelands(self, player: Player) -> list[int]:
        """Lässt den Spieler drei zusammenhängende Heimat-Lichtungen wählen.

        Bereits gewählte und von anderen Fraktionen belegte Lichtungen stehen nicht zur Auswahl.
        Bei ungültiger Kombination wird neu gefragt.

        Args:
            player: Spieler, der wählt.

        Returns:
            IDs der drei gewählten Lichtungen.
        """
        available = self.board_state.homelands_available(self._enemy_homelands(player))
        while True:
            chosen: list[int] = []
            for i in (1, 2, 3):
                options = available - set(chosen)
                cid = self._ask_int(f"Homeland {i}", options)
                chosen.append(cid)
            if self._is_connected_trio(chosen):
                return chosen
            print("Invalid: each homeland must be adjacent to one other.")

    def _enemy_homelands(self, player: Player) -> set[int]:
        """Sammelt die Heimat-Lichtungen aller anderen Fraktionen.

        Args:
            player: Spieler, dessen eigene Fraktion ausgenommen wird.

        Returns:
            IDs aller gegnerischen Heimat-Lichtungen (bisher festgelegte).
        """
        enemy: set[int] = set()
        for fid, ids in self.homelands.items():
            if fid != player.faction.id:
                enemy |= ids
        return enemy

    def _set_up_cats(self, player: Player) -> None:
        """Baut die Katzen auf.

        Ablauf:
            1. Start-Vorrat setzen und drei Heimat-Lichtungen wählen.
            2. Krieger verteilen: 2 je Heimat-Lichtung, 1 auf jede andere.
            3. Festung auf einer Heimat-Lichtung platzieren, bevorzugt nicht angrenzend an
               gegnerische Heimaten.
            4. Je ein Gebäude pro Gebäudetyp auf verschiedenen Heimat-Lichtungen bauen.

        Args:
            player: Spieler der Katzen-Fraktion.

        Raises:
            ValueError: Wenn auf einer Lichtung kein Bauplatz frei ist.
        """
        logger = logging.getLogger(GAME_SETUP).getChild(player.faction.id)
        logger.debug("Setting up cats")
        player.set_start_supply()
        board = self.board_state

        homelands = self._ask_homelands(player)
        self.homelands[player.faction.id] = set(homelands)
        logger.debug("Homelands chosen: %s", homelands)

        for clearing in board.clearings:
            amount = 2 if clearing.id in homelands else 1
            clearing.add_warriors(player.faction.id, amount)
            player.warriors -= amount
        logger.debug("Troops deployed, %d warriors left in supply", player.warriors)

        keep_options = set(homelands)
        enemy_ids = self._enemy_homelands(player)
        if enemy_ids:
            enemy_adjacent: set[int] = set()
            for cid in enemy_ids:
                enemy_adjacent |= board.clearings_by_id[cid].neighbor_ids
            if keep_options - enemy_adjacent:
                keep_options -= enemy_adjacent
            else:
                logger.warning("No keep spot away from enemy homelands, free choice.")
        keep_id = self._ask_int("Keep-Clearing", keep_options)
        keep = board.clearings_by_id[keep_id]
        player.tokens["keep"] -= 1
        keep.tokens.setdefault(player.faction.id, {})["keep"] = 1
        logger.debug("Keep on clearing %s", keep_id)

        used: set[int] = set()
        for building in player.faction.buildings:
            options = set(homelands) - used
            cid = self._ask_int(f"Where to build: {building}?", options)
            target = board.clearings_by_id[cid]
            if target.free_spots() < 1:
                raise ValueError(f"Clearing {cid} has no free spots.")
            target.add_building(player.faction.id, building)
            player.buildings[building] -= 1
            used.add(cid)
            logger.debug("%s built on clearing %s", building, cid)

        logger.info(
            "Setup done: %d warriors, %s buildings, %s token in supply",
            player.warriors,
            player.buildings,
            player.tokens,
        )

    def _set_up_birds(self, player: Player) -> None:
        """Baut die Vögel auf.

        Ablauf:
            1. Start-Vorrat setzen und Heimat-Lichtung am Kartenrand wählen. Bevorzugt mit
               Mindestabstand 3 zu allen gegnerischen Heimaten, sonst zumindest nicht angrenzend,
               sonst freie Wahl.
            2. Dort ein Nest und 6 Krieger platzieren.
            3. Anführer wählen und dessen Wesire in die Spalten legen.

        Args:
            player: Spieler der Vogel-Fraktion.

        Raises:
            ValueError: Wenn auf der Heimat-Lichtung kein Bauplatz frei ist.
        """
        logger = logging.getLogger(GAME_SETUP).getChild(player.faction.id)
        player.set_start_supply()
        board = self.board_state

        # Heimat: am Rand, Stufenleiter beim Abstand (2+ Lichtungen → nicht angrenzend → frei)
        enemy_ids = self._enemy_homelands(player)
        options = board.homelands_available(enemy_ids) & board.map.edge_clearings
        if enemy_ids:
            dist_by_enemy = {
                e: board.distances_from(e) for e in enemy_ids
            }  # NEU: einmal pro Feind
            enemy_adjacent: set[int] = set()
            for cid in enemy_ids:
                enemy_adjacent |= board.clearings_by_id[cid].neighbor_ids
            with_distance = {
                cid
                for cid in options
                if all(
                    d[cid] >= 3 for d in dist_by_enemy.values()
                )  # nutzt Vorberechnung
            }
            if with_distance:
                options = with_distance
            elif options - enemy_adjacent:
                options -= enemy_adjacent
                logger.warning(
                    "No homeland with 2+ clearings distance, pick non-adjacent."
                )
            else:
                logger.warning("No non-adjacent edge clearing either, free choice.")
        homeland_id = self._ask_int("Homeland", options)
        self.homelands[player.faction.id] = {homeland_id}
        logger.info("Homeland chosen: %s", homeland_id)

        # Roost (belegt einen Bauplatz) + 6 Krieger
        homeland = board.clearings_by_id[homeland_id]
        if homeland.free_spots() < 1:
            raise ValueError(f"Clearing {homeland_id} has no free spots.")
        homeland.add_building(player.faction.id, "roost")
        player.buildings["roost"] -= 1
        homeland.add_warriors(player.faction.id, 6)
        player.warriors -= 6
        logger.debug("Roost placed, %d warriors left in supply", player.warriors)

        # Leader wählen
        leaders = sorted(player.faction.faction_cards)
        logger.info("Available leaders: %s", leaders)
        index = self._ask_int("Leader (1-4)", {1, 2, 3, 4})
        player.leader = leaders[index - 1]
        logger.info("Leader chosen: %s", player.leader)

        # Viziers in die Leader-Spalten
        player.vizier_columns = list(
            player.faction.faction_cards[player.leader]["viziers"]
        )
        logger.debug("Viziers tucked into %s", player.vizier_columns)

        logger.info(
            "Setup done: %d warriors, %s buildings, leader %s",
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
