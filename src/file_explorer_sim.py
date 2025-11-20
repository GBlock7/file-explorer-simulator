"""
File Explorer Simulator

Console-based simulator with custom data structures for directories/files.
Implements root list, deletion stack (undo), print queue, recursive search
and display, linear search helpers, and insertion sort on the root.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Iterable, Optional


class Node:
    """
    Basic tree node representing a file or directory.

    Attributes:
        id: Unique identifier.
        name: Display name.
        size: File size (directories may track aggregate size).
        is_directory: True if this node is a directory.
        children: List of child nodes if directory, else empty.
    """

    def __init__(self, node_id: int, name: str, size: int, is_directory: bool):
        self.id = node_id
        self.name = name
        self.size = size
        self.is_directory = is_directory
        self.children: list[Node] = []

    def __repr__(self) -> str:  # pragma: no cover - trust repr output
        kind = "DIR" if self.is_directory else "FILE"
        return f"<{kind} {self.id}:{self.name} ({self.size})>"


@dataclass
class DeletedRecord:
    node: Node
    parent: Optional[Node]
    index: int


def find_node_recursive(node: Node, node_id: int) -> Optional[Node]:
    """Recursive DFS search by id."""
    if node.id == node_id:
        return node
    if node.is_directory:
        for child in node.children:
            found = find_node_recursive(child, node_id)
            if found:
                return found
    return None


def linear_search(nodes: Iterable[Node], predicate: Callable[[Node], bool]) -> Optional[Node]:
    """Simple linear search helper."""
    for node in nodes:
        if predicate(node):
            return node
    return None


def insertion_sort_by_size(nodes: list[Node]) -> None:
    """In-place insertion sort ascending by size."""
    for i in range(1, len(nodes)):
        key = nodes[i]
        j = i - 1
        while j >= 0 and nodes[j].size > key.size:
            nodes[j + 1] = nodes[j]
            j -= 1
        nodes[j + 1] = key


def display_tree(node: Node, indent: str = "") -> None:
    """Recursive display of the tree."""
    marker = "[D]" if node.is_directory else "[F]"
    print(f"{indent}{marker} {node.name} (id={node.id}, size={node.size})")
    if node.is_directory:
        for child in node.children:
            display_tree(child, indent + "  ")


class FileExplorer:
    def __init__(self) -> None:
        self.roots: list[Node] = []
        self.deletion_history: list[DeletedRecord] = []
        self.print_queue: list[Node] = []

    # Command implementations
    def add_file(self, node_id: int, name: str, size: int) -> None:
        self.roots.append(Node(node_id, name, size, is_directory=False))
        print(f"Added file '{name}' at root.")

    def add_dir(self, node_id: int, name: str) -> None:
        self.roots.append(Node(node_id, name, size=0, is_directory=True))
        print(f"Added directory '{name}' at root.")

    def add_sub(self, parent_id: int, node_id: int, name: str, size: int, is_dir: bool) -> None:
        parent = self._find_any(parent_id)
        if not parent or not parent.is_directory:
            print("Parent directory not found.")
            return
        parent.children.append(Node(node_id, name, size, is_dir))
        print(f"Added {'directory' if is_dir else 'file'} '{name}' under '{parent.name}'.")

    def show(self) -> None:
        if not self.roots:
            print("No items to show.")
            return
        for node in self.roots:
            display_tree(node)

    def sort_by_size(self) -> None:
        insertion_sort_by_size(self.roots)
        print("Root items sorted ascending by size.")

    def delete(self, target_id: int) -> None:
        parent, idx, node = self._locate_with_parent(target_id)
        if node is None:
            print("Node not found.")
            return
        if parent is None:
            removed = self.roots.pop(idx)
        else:
            removed = parent.children.pop(idx)
        self.deletion_history.append(DeletedRecord(node=removed, parent=parent, index=idx))
        print(f"Deleted '{removed.name}'. Use undo to restore.")

    def undo(self) -> None:
        if not self.deletion_history:
            print("Nothing to undo.")
            return
        record = self.deletion_history.pop()
        if record.parent is None:
            self.roots.insert(record.index, record.node)
        else:
            record.parent.children.insert(record.index, record.node)
        print(f"Restored '{record.node.name}'.")

    def enqueue_print(self, target_id: int) -> None:
        node = self._find_any(target_id)
        if not node:
            print("Node not found.")
            return
        self.print_queue.append(node)
        print(f"Queued '{node.name}' for printing.")

    def show_queue(self) -> None:
        if not self.print_queue:
            print("Print queue empty.")
            return
        for i, node in enumerate(self.print_queue, start=1):
            print(f"{i}. {node.name} (id={node.id}, size={node.size})")

    # Helpers
    def _find_any(self, node_id: int) -> Optional[Node]:
        for root in self.roots:
            found = find_node_recursive(root, node_id)
            if found:
                return found
        return None

    def _locate_with_parent(self, target_id: int) -> tuple[Optional[Node], int, Optional[Node]]:
        """Return parent, index, and node; parent None indicates root."""
        for idx, root in enumerate(self.roots):
            if root.id == target_id:
                return None, idx, root
            if root.is_directory:
                parent, child_idx, node = self._locate_in_children(root, target_id)
                if node:
                    return parent, child_idx, node
        return None, -1, None

    def _locate_in_children(self, parent: Node, target_id: int) -> tuple[Optional[Node], int, Optional[Node]]:
        for idx, child in enumerate(parent.children):
            if child.id == target_id:
                return parent, idx, child
            if child.is_directory:
                found_parent, found_idx, found_node = self._locate_in_children(child, target_id)
                if found_node:
                    return found_parent, found_idx, found_node
        return None, -1, None

    # CLI loop
    def run(self) -> None:
        print("File Explorer Simulator. Type 'help' for commands.")
        while True:
            raw = input("> ").strip()
            if not raw:
                continue
            parts = raw.split()
            cmd, args = parts[0].lower(), parts[1:]
            if cmd == "exit":
                print("Goodbye.")
                break
            self._dispatch(cmd, args)

    def _dispatch(self, cmd: str, args: list[str]) -> None:
        command_handlers = {
            "add_file": self._handle_add_file,
            "add_dir": self._handle_add_dir,
            "add_sub": self._handle_add_sub,
            "show": lambda _: self.show(),
            "sort": lambda _: self.sort_by_size(),
            "delete": self._handle_delete,
            "undo": lambda _: self.undo(),
            "print": self._handle_print,
            "show_queue": lambda _: self.show_queue(),
            "help": lambda _: self._print_help(),
        }
        handler = command_handlers.get(cmd)
        if not handler:
            print("Unknown command. Type 'help' for usage.")
            return
        handler(args)

    # CLI handlers
    def _handle_add_file(self, args: list[str]) -> None:
        if len(args) < 3:
            print("Usage: add_file <id> <name> <size>")
            return
        node_id, name, size = int(args[0]), args[1], int(args[2])
        self.add_file(node_id, name, size)

    def _handle_add_dir(self, args: list[str]) -> None:
        if len(args) < 2:
            print("Usage: add_dir <id> <name>")
            return
        node_id, name = int(args[0]), args[1]
        self.add_dir(node_id, name)

    def _handle_add_sub(self, args: list[str]) -> None:
        if len(args) < 5:
            print("Usage: add_sub <parent_id> <id> <name> <size> <dir|file>")
            return
        parent_id, node_id = int(args[0]), int(args[1])
        name, size = args[2], int(args[3])
        is_dir = args[4].lower() == "dir"
        self.add_sub(parent_id, node_id, name, size, is_dir)

    def _handle_delete(self, args: list[str]) -> None:
        if len(args) < 1:
            print("Usage: delete <id>")
            return
        self.delete(int(args[0]))

    def _handle_print(self, args: list[str]) -> None:
        if len(args) < 1:
            print("Usage: print <id>")
            return
        self.enqueue_print(int(args[0]))

    # Help text
    def _print_help(self) -> None:
        print("\nCommands:")
        print("  add_file <id> <name> <size>     Add a file to root")
        print("  add_dir <id> <name>             Add a directory to root")
        print("  add_sub <parent_id> <id> <name> <size> <dir|file>")
        print("                                   Add node under a parent directory")
        print("  show                            Display the entire tree")
        print("  sort                            Insertion sort root by size (asc)")
        print("  delete <id>                     Delete a node (push to undo stack)")
        print("  undo                            Restore last deleted node")
        print("  print <id>                      Enqueue a node into the print queue")
        print("  show_queue                      Display the print queue")
        print("  help                            Show this menu")
        print("  exit                            Quit")
        print()


def demo_find_node_recursive() -> None:
    """Quick test to confirm recursive search finds deep children."""
    root = Node(1, "root", 0, True)
    child_a = Node(2, "A", 10, True)
    child_b = Node(3, "B", 20, False)
    grandchild = Node(4, "A1", 5, False)
    child_a.children.append(grandchild)
    root.children.extend([child_a, child_b])
    found = find_node_recursive(root, 4)
    print("Recursive search test:", "PASS" if found is grandchild else "FAIL")


def main() -> None:
    demo_find_node_recursive()
    explorer = FileExplorer()
    explorer.run()


if __name__ == "__main__":
    main()
