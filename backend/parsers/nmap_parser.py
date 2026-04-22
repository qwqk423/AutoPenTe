"""nmap 扫描结果解析器 - 将 XML 输出转换为结构化 JSON"""
import json
import re
from typing import Optional, Dict, Any, List
from xml.etree import ElementTree


class NmapParser:
    """解析 nmap XML 输出，提取端口、服务、版本等信息"""

    @staticmethod
    def parse(nmap_output: str) -> Optional[Dict[str, Any]]:
        """
        解析 nmap 输出
        支持 XML 格式 (-oX) 和文本格式
        """
        if not nmap_output or not nmap_output.strip():
            return None

        nmap_output = nmap_output.strip()

        if nmap_output.startswith("<?xml") or nmap_output.startswith("<nmaprun"):
            return NmapParser._parse_xml(nmap_output)
        else:
            return NmapParser._parse_text(nmap_output)

    @staticmethod
    def _parse_xml(xml_output: str) -> Optional[Dict[str, Any]]:
        """解析 XML 格式的 nmap 输出"""
        try:
            root = ElementTree.fromstring(xml_output)
        except ElementTree.ParseError as e:
            return {"error": f"XML 解析失败: {e}", "raw": xml_output[:500]}

        result = {
            "scanner": "nmap",
            "nmaprun": {},
            "hosts": []
        }

        nmaprun = root.attrib
        result["nmaprun"] = {
            "version": nmaprun.get("version", ""),
            "start": nmaprun.get("start", ""),
            "args": nmaprun.get("args", "")
        }

        for host_elem in root.findall("host"):
            host = NmapParser._parse_host_element(host_elem)
            if host:
                result["hosts"].append(host)

        scan_info = root.find("scaninfo")
        if scan_info is not None:
            result["scaninfo"] = {
                "type": scan_info.attrib.get("type", ""),
                "protocol": scan_info.attrib.get("protocol", ""),
                "numservices": scan_info.attrib.get("numservices", ""),
                "services": scan_info.attrib.get("services", "")
            }

        runstats = root.find("runstats")
        if runstats is not None:
            finished = runstats.find("finished")
            if finished is not None:
                result["finished"] = finished.attrib

        return result

    @staticmethod
    def _parse_host_element(host_elem) -> Optional[Dict[str, Any]]:
        """解析单个 host 元素"""
        host = {
            "status": "unknown",
            "addresses": [],
            "hostnames": [],
            "ports": [],
            "os": None
        }

        status = host_elem.find("status")
        if status is not None:
            host["status"] = status.attrib.get("state", "unknown")

        for addr in host_elem.findall("address"):
            addr_info = {
                "addr": addr.attrib.get("addr", ""),
                "addrtype": addr.attrib.get("addrtype", "")
            }
            host["addresses"].append(addr_info)

        hostnames = host_elem.find("hostnames")
        if hostnames is not None:
            for hn in hostnames.findall("hostname"):
                host["hostnames"].append(hn.attrib.get("name", ""))

        for port in host_elem.findall("ports/port"):
            port_info = NmapParser._parse_port_element(port)
            if port_info:
                host["ports"].append(port_info)

        os = host_elem.find("os")
        if os is not None:
            osmatch = os.find("osmatch")
            if osmatch is not None:
                host["os"] = {
                    "name": osmatch.attrib.get("name", ""),
                    "accuracy": osmatch.attrib.get("accuracy", ""),
                    "line": osmatch.attrib.get("line", "")
                }

        return host

    @staticmethod
    def _parse_port_element(port_elem) -> Optional[Dict[str, Any]]:
        """解析单个 port 元素"""
        port_id = port_elem.attrib.get("portid", "")
        protocol = port_elem.attrib.get("protocol", "")

        state = port_elem.find("state")
        state_reason = state.attrib.get("reason", "") if state is not None else ""

        service = port_elem.find("service")
        service_info = None
        if service is not None:
            service_info = {
                "name": service.attrib.get("name", ""),
                "product": service.attrib.get("product", ""),
                "version": service.attrib.get("version", ""),
                "extrainfo": service.attrib.get("extrainfo", ""),
                "ostype": service.attrib.get("ostype", ""),
                "method": service.attrib.get("method", ""),
                "conf": service.attrib.get("conf", "")
            }

        port_info = {
            "portid": port_id,
            "protocol": protocol,
            "state": state_reason,
            "service": service_info
        }

        scripts = []
        for script in port_elem.findall("script"):
            script_info = {
                "id": script.attrib.get("id", ""),
                "output": script.attrib.get("output", "")
            }
            scripts.append(script_info)

        if scripts:
            port_info["scripts"] = scripts

        return port_info

    @staticmethod
    def _parse_text(text_output: str) -> Optional[Dict[str, Any]]:
        """解析文本格式的 nmap 输出（简化版）"""
        result = {
            "scanner": "nmap",
            "format": "text",
            "ports": [],
            "hosts": []
        }

        lines = text_output.split("\n")

        open_ports = []
        for line in lines:
            line = line.strip()

            port_match = re.match(r"^(\d+)/(tcp|udp)\s+(open|closed|filtered)\s*(.*)$", line)
            if port_match:
                port_id = port_match.group(1)
                protocol = port_match.group(2)
                state = port_match.group(3)
                service_info = port_match.group(4).strip()

                port_entry = {
                    "portid": port_id,
                    "protocol": protocol,
                    "state": state,
                    "service": {"name": service_info.split()[0] if service_info else ""}
                }
                open_ports.append(port_entry)

        if open_ports:
            result["ports"] = open_ports
            result["hosts"].append({
                "status": "up",
                "ports": open_ports
            })

        return result if result["ports"] else None

    @staticmethod
    def extract_summary(parsed: Dict[str, Any]) -> str:
        """从解析结果中提取摘要信息"""
        if not parsed or "error" in parsed:
            return ""

        summary_parts = []

        hosts = parsed.get("hosts", [])
        if hosts:
            summary_parts.append(f"主机数量: {len(hosts)}")

            for host in hosts:
                ports = host.get("ports", [])
                open_ports = [p for p in ports if p.get("state") == "open"]
                if open_ports:
                    port_list = ", ".join([f"{p['portid']}/{p.get('protocol','tcp')}" for p in open_ports[:5]])
                    if len(open_ports) > 5:
                        port_list += f" ... (+{len(open_ports)-5} more)"
                    summary_parts.append(f"开放端口: {port_list}")

                    for p in open_ports:
                        svc = p.get("service", {})
                        if svc and svc.get("product"):
                            summary_parts.append(f"  {p['portid']}: {svc.get('product')} {svc.get('version', '')}")

        return "\n".join(summary_parts)
