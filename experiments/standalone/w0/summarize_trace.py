"""Reduce a dedicated strace -f -yy -s 0 run to counts. Never check in raw traces."""
import json
from pathlib import Path
import re
import sys

for path in sys.argv[1:]:
    text = Path(path).read_text(errors='replace').splitlines()
    network = [line for line in text if ' connect(' in line and 'sa_family=AF_INET' in line]
    resolver = [line for line in network if 'htons(53)' in line]
    routes = [line for line in network if 'htons(443)' in line]
    sends = [line for line in text if re.search(r' (?:writev?|sendto|sendm?msg)\(\d+<UDP', line)]
    ids = {match.group() for line in resolver if (match := re.search(r'UDP:\[\d+\]', line))}
    print(json.dumps(dict(label=Path(path).stem, udp53_connect=len(resolver),
                          udp53_send_calls=sum(any(identifier in line for identifier in ids) for line in sends),
                          udp_send_calls=len(sends), udp6_443_unreachable=sum(
                              'UDPv6' in line and 'ENETUNREACH' in line for line in routes),
                          loopback_connect=sum('"127.0.0.1"' in line for line in network),
                          other_connect=sum('htons(53)' not in line and 'htons(443)' not in line and
                                            '"127.0.0.1"' not in line for line in network))))
