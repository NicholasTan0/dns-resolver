import dns.message, dns.query, dns.rdatatype, dns.rdataclass, dns.name, dns.flags, dns.rcode
import time, datetime

root_servers = [
    "198.41.0.4","199.9.14.201","192.33.4.12","199.7.91.13","192.203.230.10",
    "192.5.5.241","192.112.36.4","198.97.190.53","192.36.148.17","192.58.128.30",
    "193.0.14.129","199.7.83.42","202.12.27.33"
]

NS_CACHE = {}

class DNSError(Exception):
    pass

def ask(server, qname, rdtype, timeout=2):
    q = dns.message.make_query(qname, rdtype)
    try:
        response, _ = dns.query.udp_with_fallback(q, server, timeout=timeout)
        return response
    except Exception:
        return None

def resolve(domain, rdtype=dns.rdatatype.A, _cname_chain=None):
    if _cname_chain is None:
        _cname_chain = set()

    qname = dns.name.from_text(domain)

    if domain.lower().rstrip('.') in _cname_chain:
        raise DNSError("CNAME loop detected")
    _cname_chain.add(domain.lower().rstrip('.'))

    servers = root_servers.copy()
    visited = set()

    while servers:
        server = servers.pop(0)
        if server in visited:
            continue
        visited.add(server)

        resp = ask(server, qname, rdtype)
        if not resp:
            continue

        if resp.rcode() == dns.rcode.NXDOMAIN:
            raise DNSError(f"NXDOMAIN: {domain} does not exist")

        if resp.answer:
            for rrset in resp.answer:
                if rrset.rdtype == dns.rdatatype.A:
                    return rrset
                elif rrset.rdtype == dns.rdatatype.CNAME:
                    target = str(rrset[0].target)
                    return resolve(target, dns.rdatatype.A, _cname_chain)
            raise DNSError(f"No answer (no A record) for {domain}")

        ns_names = []
        for rrset in resp.authority:
            if rrset.rdtype == dns.rdatatype.NS:
                ns_names.extend([rr.target.to_text() for rr in rrset])
            elif rrset.rdtype == dns.rdatatype.SOA and resp.rcode() == dns.rcode.NOERROR and not resp.answer:
                raise DNSError(f"No answer (NODATA) for {domain}")

        glue = []
        for rrset in resp.additional:
            if rrset.rdtype == dns.rdatatype.A:
                glue.extend([r.address for r in rrset])

        if glue:
            servers.extend(glue)
        elif ns_names:
            for ns in ns_names:
                if ns in NS_CACHE:
                    servers.extend(NS_CACHE[ns])
                    continue
                try:
                    ns_rrset = resolve(ns, dns.rdatatype.A, set())
                except DNSError:
                    ns_rrset = None
                if ns_rrset:
                    ips = [rr.address for rr in ns_rrset]
                    NS_CACHE[ns] = ips
                    servers.extend(ips)

    raise DNSError(f"No name server could resolve {domain} (resolution failed / timeout)")

def main(domain):
    start = time.time()
    try:
        rrset = resolve(domain, dns.rdatatype.A)
    except DNSError as e:
        print("Error:", e)
        return
    except Exception as e:
        print("Unexpected error:", e)
        return
    elapsed = int((time.time() - start) * 1000)

    print("\nQUESTION SECTION:")
    print(f"{domain:<30} {'':<5} {'IN':<5} {'A':<5}")
    print("\nANSWER SECTION:")
    for rr in rrset:
        print(f"{domain:<30} {rrset.ttl:<6} {dns.rdataclass.to_text(rrset.rdclass):<5} {dns.rdatatype.to_text(rrset.rdtype):<5} {rr.address}")
    print(f"\nQuery time: {elapsed} msec")
    print("WHEN:", datetime.datetime.now().strftime("%c"))

if __name__ == "__main__":
    domain = input("Enter a domain: ").rstrip(".")
    main(domain)