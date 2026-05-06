from __future__ import annotations

from datetime import datetime, timezone
from typing import Dict, Any, List, Optional


# Service layer: system health aggregation
class SystemHealthService:
    """
    System health monitoring service that aggregates metrics and produces
    health status, alerts, and performance indicators.
    """

    def __init__(
        self, metrics_client, alert_thresholds: Optional[Dict[str, Any]] = None
    ) -> None:
        """
        Initialize the health service.

        Args:
            metrics_client: Client that provides async collect() -> Dict[str,Any]
            alert_thresholds: Custom thresholds for alerts (optional)
        """
        self.metrics_client = metrics_client
        self.alert_thresholds = alert_thresholds or {
            "cpu_warning": 70.0,
            "cpu_critical": 90.0,
            "memory_warning": 80.0,
            "memory_critical": 90.0,
            "disk_warning": 80.0,
            "disk_critical": 90.0,
            "swap_warning": 50.0,
            "swap_critical": 80.0,
            "min_available_memory_mb": 100,  # 100MB
            "min_disk_space_gb": 1.0,  # 1GB
        }
        self._last_metrics = None

    async def get_health(self) -> Dict[str, Any]:
        """
        Get comprehensive system health status with metrics and alerts.

        Returns:
            Dictionary containing:
            - status: Overall system status (ok/warning/critical)
            - metrics: Raw system metrics
            - alerts: List of active alerts
            - summary: Aggregated health indicators
            - timestamp: ISO 8601 timestamp of the check
        """
        try:
            metrics = await self.metrics_client.collect()
            self._last_metrics = metrics

            # Process metrics and generate alerts
            alerts = self._check_metrics(metrics)

            # Determine overall status
            status = self._determine_status(alerts)

            # Generate summary
            summary = self._generate_summary(metrics)

            return {
                "status": status,
                "metrics": metrics,
                "alerts": alerts,
                "summary": summary,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }

        except Exception as e:
            return {
                "status": "critical",
                "metrics": {},
                "alerts": [
                    {
                        "level": "critical",
                        "message": f"Failed to collect system metrics: {str(e)}",
                        "component": "system",
                    }
                ],
                "summary": {
                    "system_status": "critical",
                    "services": {},
                    "resources": {},
                },
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }

    def _check_metrics(self, metrics: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Check metrics against thresholds and generate alerts."""
        alerts = []

        # CPU Checks
        if "cpu" in metrics and metrics["cpu"].get("percent") is not None:
            cpu_pct = metrics["cpu"]["percent"]
            if cpu_pct >= self.alert_thresholds["cpu_critical"]:
                alerts.append(
                    {
                        "level": "critical",
                        "message": f"Critical CPU usage: {cpu_pct:.1f}%",
                        "component": "cpu",
                        "value": cpu_pct,
                        "threshold": self.alert_thresholds["cpu_critical"],
                    }
                )
            elif cpu_pct >= self.alert_thresholds["cpu_warning"]:
                alerts.append(
                    {
                        "level": "warning",
                        "message": f"High CPU usage: {cpu_pct:.1f}%",
                        "component": "cpu",
                        "value": cpu_pct,
                        "threshold": self.alert_thresholds["cpu_warning"],
                    }
                )

        # Memory Checks
        if "memory" in metrics and metrics["memory"].get("percent") is not None:
            mem_pct = metrics["memory"]["percent"]
            available_mb = metrics["memory"].get("available", 0) / (
                1024 * 1024
            )  # Convert to MB

            if mem_pct >= self.alert_thresholds["memory_critical"]:
                alerts.append(
                    {
                        "level": "critical",
                        "message": f"Critical memory usage: {mem_pct:.1f}%",
                        "component": "memory",
                        "value": mem_pct,
                        "threshold": self.alert_thresholds["memory_critical"],
                    }
                )
            elif mem_pct >= self.alert_thresholds["memory_warning"]:
                alerts.append(
                    {
                        "level": "warning",
                        "message": f"High memory usage: {mem_pct:.1f}%",
                        "component": "memory",
                        "value": mem_pct,
                        "threshold": self.alert_thresholds["memory_warning"],
                    }
                )

            if available_mb < self.alert_thresholds["min_available_memory_mb"]:
                alerts.append(
                    {
                        "level": "critical",
                        "message": f"Low available memory: {available_mb:.1f}MB",
                        "component": "memory",
                        "value": available_mb,
                        "threshold": f">{self.alert_thresholds['min_available_memory_mb']}MB",
                    }
                )

        # Disk Checks
        if "disk" in metrics and isinstance(metrics["disk"], dict):
            for mount, disk in metrics["disk"].items():
                if disk.get("percent") is not None:
                    if disk["percent"] >= self.alert_thresholds["disk_critical"]:
                        alerts.append(
                            {
                                "level": "critical",
                                "message": f"Critical disk usage on {mount}: {disk['percent']:.1f}%",
                                "component": f"disk:{mount}",
                                "value": disk["percent"],
                                "threshold": self.alert_thresholds["disk_critical"],
                            }
                        )
                    elif disk["percent"] >= self.alert_thresholds["disk_warning"]:
                        alerts.append(
                            {
                                "level": "warning",
                                "message": f"High disk usage on {mount}: {disk['percent']:.1f}%",
                                "component": f"disk:{mount}",
                                "value": disk["percent"],
                                "threshold": self.alert_thresholds["disk_warning"],
                            }
                        )

                    # Check available space in GB
                    free_gb = disk.get("free", 0) / (1024**3)
                    if free_gb < self.alert_thresholds["min_disk_space_gb"]:
                        alerts.append(
                            {
                                "level": "critical",
                                "message": f"Low disk space on {mount}: {free_gb:.1f}GB free",
                                "component": f"disk:{mount}",
                                "value": free_gb,
                                "threshold": f">{self.alert_thresholds['min_disk_space_gb']}GB",
                            }
                        )

        # Swap Checks
        if (
            "memory" in metrics
            and "swap_percent" in metrics["memory"]
            and metrics["memory"]["swap_percent"] is not None
        ):
            swap_pct = metrics["memory"]["swap_percent"]
            if swap_pct >= self.alert_thresholds["swap_critical"]:
                alerts.append(
                    {
                        "level": "critical",
                        "message": f"Critical swap usage: {swap_pct:.1f}%",
                        "component": "swap",
                        "value": swap_pct,
                        "threshold": self.alert_thresholds["swap_critical"],
                    }
                )
            elif swap_pct >= self.alert_thresholds["swap_warning"]:
                alerts.append(
                    {
                        "level": "warning",
                        "message": f"High swap usage: {swap_pct:.1f}%",
                        "component": "swap",
                        "value": swap_pct,
                        "threshold": self.alert_thresholds["swap_warning"],
                    }
                )

        return alerts

    def _determine_status(self, alerts: List[Dict[str, Any]]) -> str:
        """Determine overall system status based on active alerts."""
        if not alerts:
            return "ok"

        # Check for any critical alerts
        if any(alert["level"] == "critical" for alert in alerts):
            return "critical"

        # Check for any warning alerts
        if any(alert["level"] == "warning" for alert in alerts):
            return "warning"

        return "ok"

    def _generate_summary(self, metrics: Dict[str, Any]) -> Dict[str, Any]:
        """Generate a summary of system health and resource usage."""
        summary = {
            "system_status": "ok",  # Will be updated by _determine_status
            "resources": {},
            "services": {},
        }

        # CPU Summary
        if "cpu" in metrics:
            cpu = metrics["cpu"]
            summary["resources"]["cpu"] = {
                "usage_percent": cpu.get("percent"),
                "cores": cpu.get("count"),
                "load_avg": cpu.get("load_avg"),
            }

        # Memory Summary
        if "memory" in metrics:
            mem = metrics["memory"]
            summary["resources"]["memory"] = {
                "used_percent": mem.get("percent"),
                "total_gb": round(mem.get("total", 0) / (1024**3), 2)
                if mem.get("total")
                else None,
                "used_gb": round(mem.get("used", 0) / (1024**3), 2)
                if mem.get("used")
                else None,
                "available_gb": round(mem.get("available", 0) / (1024**3), 2)
                if mem.get("available")
                else None,
            }

        # Disk Summary
        if "disk" in metrics and isinstance(metrics["disk"], dict):
            disk_summary = {}
            for mount, disk in metrics["disk"].items():
                disk_summary[mount] = {
                    "used_percent": disk.get("percent"),
                    "total_gb": round(disk.get("total", 0) / (1024**3), 2)
                    if disk.get("total")
                    else None,
                    "used_gb": round(disk.get("used", 0) / (1024**3), 2)
                    if disk.get("used")
                    else None,
                    "free_gb": round(disk.get("free", 0) / (1024**3), 2)
                    if disk.get("free")
                    else None,
                    "device": disk.get("device"),
                    "fstype": disk.get("fstype"),
                }

            summary["resources"]["disks"] = disk_summary

        # Network Summary
        if "network" in metrics:
            net = metrics["network"]
            summary["resources"]["network"] = {
                "bytes_sent_mb": round(net.get("bytes_sent", 0) / (1024 * 1024), 2)
                if net.get("bytes_sent")
                else None,
                "bytes_recv_mb": round(net.get("bytes_recv", 0) / (1024 * 1024), 2)
                if net.get("bytes_recv")
                else None,
                "active_connections": net.get("active_connections"),
            }

        # System Info
        if "system" in metrics:
            sys_info = metrics["system"]
            summary["system"] = {
                "process_count": sys_info.get("process_count"),
                "uptime_seconds": sys_info.get("uptime_seconds"),
                "boot_time": sys_info.get("boot_time"),
                "boot_time_iso": datetime.fromtimestamp(
                    sys_info["boot_time"]
                ).isoformat()
                if sys_info.get("boot_time")
                else None,
            }

        return summary
