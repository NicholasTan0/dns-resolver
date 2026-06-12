# Custom Iterative DNS Resolver

## Description

dns_resolver.py is a lightweight, command-line DNS lookup tool written in Python. It mimics the basic behavior of the standard network administration command "dig" by executing iterative DNS queries entirely from scratch.

Instead of relying on a local DNS resolver or a public server (like Google's 8.8.8.8) to do the heavy lifting, this resolver begins its resolution process at the official Root DNS servers. It traces down the hierarchical chain through Top-Level Domain (TLD) servers and authoritative name servers until it locates the final "A" record for a target domain.

## Key Technical Features

* Iterative Resolution Mechanics: Disables structural recursive processing. It handles referrals manually using the DNS response properties (Authority and Additional sections).
* Comprehensive CNAME Handling: Automatically detects when a domain resolves to an alias (CNAME) instead of an IP address, safely breaking tracking configurations and restarting the iterative lookup chain for the target hostname until the true IP addresses are uncovered.
* Glue Record Dependency Resolution: When an authoritative name server hostname lacks an immediate accompanying IP address (Glue Record) inside the additional fields section, the resolver pauses to iteratively resolve the name server's IP address beforehand, caching it safely to speed up sub-lookups.
* Loop Protection: Built-in cyclic verification tags are evaluated dynamically during CNAME expansion and out-of-band name server resolutions to actively prevent infinite lookup errors.

## Prerequisites

This program relies on Python 3 and the third-party dnspython package to handle low-level packet construction and network transfers.

You can install the dependency using pip:
pip install dnspython

## How It Works

1. You provide a domain name (e.g., [www.cnn.com](https://www.cnn.com)).
2. The code loads a static list of the 13 Root DNS servers.
3. It asks a root server for the target record. The root server returns a referral list pointing to the responsible TLD name servers (e.g., the servers responsible for ".com").
4. The script progresses down the tree, extracting IP addresses from the "Additional" (Glue) records or resolving Name Server (NS) hostnames manually.
5. Once it targets the final Authoritative server, it captures the underlying "A" record mapping and displays the telemetry dataset to the user interface.

## Usage

Run the script using python3 from your terminal environment:

python3 dns_resolver.py

When prompted by the program, input the domain target you wish to map out.

Example interaction and output format:

Enter a domain: [www.cnn.com](https://www.cnn.com)

QUESTION SECTION:
[www.cnn.com](https://www.cnn.com).                                IN    A

ANSWER SECTION:
[www.cnn.com](https://www.cnn.com).                   262    IN    A     151.101.209.67

Query time: 145 msec
WHEN: Fri Jun 12 00:00:00 2026

## Error Handling

The resolution loop monitors system, network, and validation limits securely. It catches and outputs meaningful descriptive errors instead of breaking when encountering structural complications such as:

* NXDOMAIN: Returned smoothly if a requested domain does not actually exist.
* NODATA / No Answer: Handled cleanly if a zone records data (like a SOA value) but has no "A" record mapped to its destination.
* Network Timeouts / Refusals: Isolates broken server connections by falling back onto alternative paths inside its routing stack.
* Loops: Halts execution immediately if circular CNAME setups attempt to trigger a recursive memory drain.
