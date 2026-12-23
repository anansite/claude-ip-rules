"""Publish the IPv4 and IPv6 destination ranges in Anthropic's inbound section."""

import argparse
import ipaddress
import json
import logging
from datetime import datetime, timezone
from pathlib import Path
import re

SOURCE = "https://platform.claude.com/docs/en/api/ip-addresses.md"
FENCE = chr(96) * 3


def inbound_networks(markdown):
    """Parse only the two fenced address lists and validate the full snapshot."""
    heading = re.compile(r"^## Inbound IP addresses[ \t]*$", re.MULTILINE)
    sections = heading.split(markdown)
    if len(sections) != 2:
        raise ValueError("Expected one Anthropic inbound IP section")
    section = re.split(r"^## ", sections[1], maxsplit=1, flags=re.MULTILINE)[0]
    blocks = re.split(r"^### ", section, flags=re.MULTILINE)[1:]
    if [block.splitlines()[0].strip() for block in blocks] != ["IPv4", "IPv6"]:
        raise ValueError("Expected separate IPv4 and IPv6 sections")

    networks = []
    for family, block in zip((4, 6), blocks):
        parts = block.split(FENCE)
        if len(parts) != 3:
            raise ValueError(f"Unexpected IPv{family} code block format")
        entries = [line.strip() for line in parts[1].splitlines()[1:] if line.strip()]
        if not entries:
            raise ValueError(f"Empty IPv{family} inbound list")
        for entry in entries:
            if "/" not in entry:
                raise ValueError(f"Expected an IPv{family} CIDR")
            network = ipaddress.ip_network(entry)
            min_prefix = 16 if family == 4 else 32
            if (network.version != family or network.prefixlen < min_prefix
                    or not network.is_global or network.is_multicast or network.is_reserved):
                raise ValueError(f"Unexpected public IPv{family} range: {network}")
            networks.append(network)

    if len(networks) > 64 or len(set(networks)) != len(networks):
        raise ValueError("Too many or duplicate inbound ranges")
    return sorted(networks, key=lambda item: (item.version, item.network_address, item.prefixlen))


def main():
    """Write the Mihomo feed and a record of the most recent successful check."""
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("markdown", type=Path)
    args = parser.parse_args()

    try:
        networks = inbound_networks(args.markdown.read_text(encoding="utf-8"))
        root = Path(__file__).resolve().parent
        (root / "Claude-IP.list").write_text(
            "".join(f"{network}\n" for network in networks), encoding="ascii", newline="\n")
        status = {"checked_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                  "network_count": len(networks), "source": SOURCE}
        (root / "status.json").write_text(json.dumps(status, indent=2) + "\n",
                                          encoding="utf-8", newline="\n")
    except (OSError, ValueError) as error:
        logging.error("Cannot prepare feed from %s: %s", SOURCE, error)
        return 1
    logging.info("Verified %d Anthropic inbound networks", len(networks))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
