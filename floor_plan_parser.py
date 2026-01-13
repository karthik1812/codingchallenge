#!/usr/bin/env python3
"""
Floor Plan Parser for Apartment And Chair Delivery Limited
Parses ASCII floor plans and counts chair types per room.
Uses flood-fill algorithm for accurate room detection.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Set, Tuple, FrozenSet
from collections import defaultdict, deque


@dataclass(frozen=True)
class Point:
    """Represents a coordinate in the floor plan."""
    x: int
    y: int


@dataclass
class Room:
    """Represents a room with its name and interior points."""
    name: str
    points: FrozenSet[Point]
    
    def contains(self, point: Point) -> bool:
        """Check if a point is inside this room."""
        return point in self.points


class FloorPlanParser:
    """Parses ASCII floor plans and extracts room and chair information."""
    
    CHAIR_TYPES = {'W', 'P', 'S', 'C'}
    WALL_CHARS = {'+', '-', '|', '/', '\\'}
    
    def __init__(self, floor_plan: List[str]):
        self.grid = floor_plan
        self.height = len(floor_plan)
        self.width = max(len(line) for line in floor_plan) if floor_plan else 0
        self.rooms: List[Room] = []
        self.chairs: List[Tuple[str, Point]] = []
        
    def parse(self) -> Tuple[List[Room], List[Tuple[str, Point]]]:
        """Parse the floor plan and extract rooms and chairs."""
        self._normalize_grid()
        self._extract_rooms()
        self._extract_chairs()
        return self.rooms, self.chairs
    
    def _normalize_grid(self):
        """Ensure all lines have the same width."""
        self.grid = [line.ljust(self.width) for line in self.grid]
    
    def _get_char(self, x: int, y: int) -> str:
        """Safely get character at position."""
        if 0 <= y < self.height and 0 <= x < len(self.grid[y]):
            return self.grid[y][x]
        return ' '
    
    def _extract_rooms(self):
        """Find all rooms by detecting room name labels and flood-filling."""
        for y, line in enumerate(self.grid):
            x = 0
            while x < len(line):
                if line[x] == '(':
                    room_name = self._extract_room_name(line, x)
                    if room_name:
                        # Start flood fill from the label position
                        room_points = self._flood_fill_room(Point(x, y))
                        if room_points:
                            self.rooms.append(Room(room_name, frozenset(room_points)))
                x += 1
    
    def _extract_room_name(self, line: str, start_x: int) -> str:
        """Extract room name from parentheses."""
        end_x = line.find(')', start_x)
        if end_x != -1:
            return line[start_x + 1:end_x].strip()
        return ""
    
    def _flood_fill_room(self, start: Point) -> Set[Point]:
        """
        Flood fill to find all interior points of a room.
        Starts from the label and expands until hitting walls.
        """
        visited = set()
        queue = deque([start])
        
        while queue:
            pos = queue.popleft()
            
            if pos in visited:
                continue
                
            # Check bounds
            if not (0 <= pos.x < self.width and 0 <= pos.y < self.height):
                continue
            
            char = self._get_char(pos.x, pos.y)
            
            # Stop at walls
            if char in self.WALL_CHARS:
                continue
            
            visited.add(pos)
            
            # Add 4-directional neighbors
            for dx, dy in [(0, 1), (0, -1), (1, 0), (-1, 0)]:
                next_pos = Point(pos.x + dx, pos.y + dy)
                if next_pos not in visited:
                    queue.append(next_pos)
        
        return visited
    
    def _extract_chairs(self):
        """Find all chairs in the floor plan."""
        for y, line in enumerate(self.grid):
            for x, char in enumerate(line):
                if char in self.CHAIR_TYPES:
                    self.chairs.append((char, Point(x, y)))


class ChairCounter:
    """Counts chairs by type for each room and total."""
    
    def __init__(self, rooms: List[Room], chairs: List[Tuple[str, Point]]):
        self.rooms = rooms
        self.chairs = chairs
    
    def count(self) -> Dict[str, Dict[str, int]]:
        """Count chairs per room and total."""
        room_counts = defaultdict(lambda: {'W': 0, 'P': 0, 'S': 0, 'C': 0})
        
        for chair_type, position in self.chairs:
            room_name = self._find_room_for_chair(position)
            if room_name:
                room_counts[room_name][chair_type] += 1
        
        # Calculate total
        total_counts = {'W': 0, 'P': 0, 'S': 0, 'C': 0}
        for counts in room_counts.values():
            for chair_type in total_counts:
                total_counts[chair_type] += counts[chair_type]
        
        result = {'total': total_counts}
        result.update(room_counts)
        return result
    
    def _find_room_for_chair(self, position: Point) -> str:
        """Find which room contains the chair."""
        for room in self.rooms:
            if room.contains(position):
                return room.name
        return None


class OutputFormatter:
    """Formats the chair count output."""
    
    @staticmethod
    def format(counts: Dict[str, Dict[str, int]]) -> str:
        """Format counts according to specification."""
        lines = []
        
        # Total first
        if 'total' in counts:
            lines.append("total:")
            lines.append(OutputFormatter._format_counts(counts['total']))
        
        # Rooms in alphabetical order
        room_names = sorted([name for name in counts.keys() if name != 'total'])
        for room_name in room_names:
            lines.append(f"{room_name}:")
            lines.append(OutputFormatter._format_counts(counts[room_name]))
        
        return '\n'.join(lines)
    
    @staticmethod
    def _format_counts(counts: Dict[str, int]) -> str:
        """Format a single count line."""
        return f"W: {counts['W']}, P: {counts['P']}, S: {counts['S']}, C: {counts['C']}"


def parse_floor_plan_file(filename: str) -> str:
    """Main entry point: parse floor plan file and return formatted output."""
    try:
        with open(filename, 'r', encoding='utf-8') as f:
            lines = f.read().splitlines()
    except UnicodeDecodeError:
        with open(filename, 'r', encoding='latin-1') as f:
            lines = f.read().splitlines()
    
    if not lines:
        raise ValueError("Floor plan file is empty")
    
    parser = FloorPlanParser(lines)
    rooms, chairs = parser.parse()
    
    if not rooms:
        raise ValueError("No rooms found in floor plan")
    
    counter = ChairCounter(rooms, chairs)
    counts = counter.count()
    
    formatter = OutputFormatter()
    return formatter.format(counts)


def main():
    """Command line interface."""
    import sys
    
    if len(sys.argv) != 2:
        print("Usage: python floor_plan_parser.py <floor_plan_file>")
        sys.exit(1)
    
    filename = sys.argv[1]
    
    try:
        output = parse_floor_plan_file(filename)
        print(output)
    except FileNotFoundError:
        print(f"Error: File '{filename}' not found.")
        sys.exit(1)
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()