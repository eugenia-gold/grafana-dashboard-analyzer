# Kubernetes / Views / Pods

**Purpose:** This dashboard provides a detailed view of individual Kubernetes pod metrics, including CPU, memory, network, and other resource usage, within a selected cluster and namespace. It is designed for use with kube-prometheus-stack and leverages modern Grafana features for monitoring pod-level performance.

| Property | Value |
|----------|-------|
| Data Source | ${datasource} |
| Refresh | 30s |
| Time Range | now-1h to now |

## Template Variables

| Variable | Type | Query | Purpose |
|----------|------|-------|---------|
| datasource | datasource | prometheus | - |
| cluster | query | label_values(kube_node_info,cluster) | - |
| namespace | query | label_values(kube_pod_info{cluster="$cluster"}, namespace) | - |
| pod | query | label_values(kube_pod_info{namespace="$namespace", cluster="$cluster"}, pod) | - |
| resolution | custom | 1s, 15s, 30s, 1m, 3m, 5m | - |
| job | query | label_values(kube_pod_info{namespace="$namespace", cluster="$cluster"},job) | - |

## Information

### How Panels Relate

These panels together form a complete snapshot of pod identity and health context. Panels 2, 33, 41, and 52 (Created by, Running on, Pod IP, Priority Class) are purely informational and use kube_pod_info to establish where the pod lives, who owns it, and how it is prioritized. Panel 53 (QOS Class) extends this by revealing resource guarantee level, which directly explains why a pod on the same node (panel 33) might be OOMKilled (panel 56) — a BestEffort or Burstable QOS class makes the pod a candidate for eviction under memory pressure. Panels 56 and 57 (Last Terminated Reason and Exit Code) then surface the concrete outcome of any such event, letting operators correlate a red OOMKilled reason with a non-zero exit code and trace it back to the node and QOS class shown in the other panels.

### Panel 2: Created by
**Type:** stat
**Query:** `kube_pod_info{namespace="$namespace", pod="$pod", cluster="$cluster"}`

**What It Shows:** Displays metadata from kube_pod_info for the selected pod, specifically showing which controller or owner created this pod (e.g., a ReplicaSet, DaemonSet, or StatefulSet name).

**When to Worry:** No numeric threshold is set (white background only). Worry if the field is empty or shows an unexpected owner, which could indicate a manually created pod lacking proper lifecycle management.

**Thresholds:** Single white threshold with no numeric step means the panel is purely informational with no color-coded alerting.

### Panel 33: Running on
**Type:** stat
**Query:** `kube_pod_info{namespace="$namespace", pod="$pod", cluster="$cluster"}`

**What It Shows:** Displays metadata from kube_pod_info showing which node the selected pod is currently scheduled and running on.

**When to Worry:** No numeric threshold is set (white background only). Worry if the pod is running on a node that is under resource pressure, cordoned, or in a different availability zone than expected.

**Thresholds:** Single white threshold with no numeric step means the panel is purely informational with no color-coded alerting.

### Panel 41: Pod IP
**Type:** stat
**Query:** `kube_pod_info{namespace="$namespace", pod="$pod", cluster="$cluster"}`

**What It Shows:** Displays metadata from kube_pod_info showing the IP address assigned to the selected pod within the cluster network.

**When to Worry:** No numeric threshold is set (white background only). Worry if the pod IP is missing or blank, which can indicate a CNI networking failure preventing the pod from receiving a valid cluster IP.

**Thresholds:** Single white threshold with no numeric step means the panel is purely informational with no color-coded alerting.

### Panel 52: Priority Class
**Type:** stat
**Query:** `kube_pod_info{namespace="$namespace", pod="$pod", priority_class!="", cluster="$cluster"}`

**What It Shows:** Displays the PriorityClass assigned to the selected pod using kube_pod_info, filtered to only show pods where a priority_class label is non-empty, indicating scheduling priority relative to other pods.

**When to Worry:** No numeric threshold is set (white background only). Worry if a critical pod has no priority class set (panel would be blank), leaving it vulnerable to preemption by lower-priority workloads.

**Thresholds:** Single white threshold with no numeric step means the panel is purely informational with no color-coded alerting.

### Panel 53: QOS Class
**Type:** stat
**Query:** `kube_pod_status_qos_class{namespace="$namespace", pod="$pod", cluster="$cluster"} > 0`

**What It Shows:** Displays the Quality of Service class of the selected pod using kube_pod_status_qos_class, filtered to values greater than 0. QOS classes are Guaranteed, Burstable, or BestEffort, encoded as numeric values by the metric.

**When to Worry:** The threshold is green starting at None (the base), meaning any valid QOS class value is shown in green. Worry if the panel is blank (no value above 0), indicating the pod QOS class cannot be determined. Also worry if the pod is BestEffort when workload criticality requires Guaranteed.

### Panel 56: Last Terminated Reason
**Type:** stat
**Query:** `kube_pod_container_status_last_terminated_reason{namespace="$namespace", pod="$pod", cluster="$cluster"}`

**What It Shows:** Displays the reason string for the last container termination event within the selected pod using kube_pod_container_status_last_terminated_reason. Common reasons include OOMKilled, Error, or Completed.

**When to Worry:** The threshold turns red at a value of 1.0. Since this metric uses label values rather than pure numbers, a value of 1 present for any container means that container has a recorded termination reason, which turns the panel red. Investigate immediately if the reason is OOMKilled (memory limit too low) or Error (application crash).

**Thresholds:** Base threshold is 'text' color (no alert) at None. At 1.0 the panel turns red, meaning any container reporting a last-terminated-reason triggers a red alert.

### Panel 57: Last Terminated Exit Code
**Type:** stat
**Query:** `kube_pod_container_status_last_terminated_exitcode{namespace="$namespace", pod="$pod", cluster="$cluster"}`

**What It Shows:** Displays the numeric exit code from the last container termination event within the selected pod using kube_pod_container_status_last_terminated_exitcode. Exit code 0 means clean exit; non-zero codes indicate failure.

**When to Worry:** At exit code 1.0 the panel turns red, signaling a general application error. At exit code 2.0 the panel turns yellow-amber (#EAB839), indicating a misuse-of-shell-builtins or specific application-defined error. Exit code 0 should display in the base text color. Any non-zero exit code warrants investigation of application logs.

**Thresholds:** Base threshold is 'text' color at None (exit code 0, clean exit). At 1.0 the panel turns red indicating a hard failure. At 2.0 the panel turns amber (#EAB839) indicating a distinct secondary error class such as a shell misuse signal or application-specific code.

## Resources

### How Panels Relate

The four gauge panels (39, 48, 40, 49) give instant aggregate health signals across all selected pods: CPU vs requests, CPU vs limits, RAM vs requests, and RAM vs limits. When any gauge turns yellow or red, the 'Resources by container' table (38) identifies which specific containers are responsible by showing raw allocated versus consumed values side by side. The two percentage time series (50 and 30) then reveal the historical trend — whether the problem is new, growing, or periodic — while the raw CPU time series (29) provides absolute consumption context to distinguish whether a high-percentage alarm is due to genuine heavy load or simply under-configured requests/limits. Together the row enables a drill-down workflow: aggregate alert → per-container culprit identification → trend analysis → root-cause determination.

### Panel 39: Total pod CPU Requests usage
**Type:** gauge
**Query:** `sum(rate(container_cpu_usage_seconds_total{namespace="$namespace", pod=~"$pod", image!="", cluster="$cluster"}[$__rate_interval])) / sum(kube_pod_container_resource_requests{namespace="$namespace", pod=~"$pod", resource="cpu", job=~"$job", cluster="$cluster"})`

**What It Shows:** Shows the percentage of CPU actually consumed by all selected pods combined, divided by the total CPU cores they have requested. A value of 0.5 means the pods are using 50% of their requested CPU allocation.

**When to Worry:** Investigate at 60% (yellow): pods are consuming most of their requested CPU and may soon be throttled or unable to handle load spikes. At 75% (red) the pods are critically close to exhausting their CPU requests; consider increasing requests or scaling out.

**Thresholds:** Green below 60%: healthy headroom. Yellow at 60%: elevated usage, monitor closely. Red at 75%: critical — pods are nearly at their requested CPU ceiling.

### Panel 48: Total pod CPU Limits usage
**Type:** gauge
**Query:** `sum(rate(container_cpu_usage_seconds_total{namespace="$namespace", pod=~"$pod", image!="", cluster="$cluster"}[$__rate_interval])) / sum(kube_pod_container_resource_limits{namespace="$namespace", pod=~"$pod", resource="cpu", job=~"$job", cluster="$cluster"})`

**What It Shows:** Shows the percentage of CPU actually consumed by all selected pods combined, divided by the total CPU limit imposed on them. A value of 0.5 means the pods are using 50% of their allowed CPU limit before the kernel starts throttling.

**When to Worry:** At 60% (yellow) of the CPU limit, throttling risk is rising and sustained performance degradation may appear. At 75% (red) the pods are close to the hard CPU limit, meaning the kernel is actively or about to start throttling container processes — urgent action is required.

**Thresholds:** Green below 60%: safe distance from throttling. Yellow at 60%: increasing throttle risk. Red at 75%: near the hard limit; CPU throttling is imminent or already occurring.

### Panel 40: Total pod RAM Requests usage
**Type:** gauge
**Query:** `sum(container_memory_working_set_bytes{namespace="$namespace", pod=~"$pod", image!="", cluster="$cluster"}) / sum(kube_pod_container_resource_requests{namespace="$namespace", pod=~"$pod", resource="memory", job=~"$job", cluster="$cluster"})`

**What It Shows:** Shows what percentage of requested memory is actually being used, measured as the working set bytes (active memory pages) of all selected pods divided by their total memory requests. A value of 0.9 means pods are using 90% of their requested memory.

**When to Worry:** At 80% (yellow) of memory requests, the pods are consuming most of the memory they asked for; review whether requests are appropriately sized. At 99% (red) pods are nearly out of their requested memory budget — OOMKill risk is very high and immediate action is needed (increase requests/limits or reduce memory pressure).

**Thresholds:** Blue below 80%: normal operation. Yellow at 80%: high memory pressure relative to requests. Red at 99%: critical — pods are on the verge of being OOM-killed.

### Panel 49: Total pod RAM Limits usage
**Type:** gauge
**Query:** `sum(container_memory_working_set_bytes{namespace="$namespace", pod=~"$pod", image!="", cluster="$cluster"}) / sum(kube_pod_container_resource_limits{namespace="$namespace", pod=~"$pod", resource="memory", job=~"$job", cluster="$cluster"}) `

**What It Shows:** Shows what percentage of the memory limit is being consumed by all selected pods combined, using working set bytes as the memory measurement. A value of 0.75 means pods are using 75% of the hard memory ceiling set by their limits.

**When to Worry:** At 60% (yellow) of the memory limit, memory usage is elevated and growing; investigate for memory leaks or under-provisioned limits. At 75% (red) pods are dangerously close to the hard memory limit, and the kernel OOM killer is likely to terminate containers imminently.

**Thresholds:** Green below 60%: comfortable headroom below limit. Yellow at 60%: elevated — risk of hitting the limit during spikes. Red at 75%: critical proximity to OOM kill boundary.

### Panel 38: Resources by container
**Type:** table
**Query:** `sum(kube_pod_container_resource_requests{namespace="$namespace", pod=~"$pod", resource="cpu", job=~"$job", cluster="$cluster"}) by (container)`

**What It Shows:** A per-container breakdown table showing: CPU requests, CPU limits, memory requests, memory limits, actual CPU usage rate, and actual memory working set — all summed across the selected pods for each container name. Provides a side-by-side comparison of allocated versus consumed resources at the container level.

**When to Worry:** There are no color thresholds on this table, but worry when actual CPU usage approaches CPU limits (throttling risk), when memory working set approaches memory limits (OOM risk), or when requests and limits are drastically mismatched — either severely over-provisioned (wasting cluster resources) or under-provisioned (causing instability).

### Panel 50: CPU Usage / Requests & Limits by container
**Type:** timeseries
**Query:** `sum(rate(container_cpu_usage_seconds_total{namespace="$namespace", pod=~"$pod", image!="", cluster="$cluster"}[$__rate_interval])) by (container) / sum(kube_pod_container_resource_requests{namespace="$namespace", pod=~"$pod", resource="cpu", job=~"$job", cluster="$cluster"}) by (container)`

**What It Shows:** Time series showing, for each container, both (1) CPU usage as a percentage of that container's CPU request, and (2) CPU usage as a percentage of that container's CPU limit. Plotting both lines per container reveals how much headroom exists relative to requests and how close each container is to throttling at its limit.

**When to Worry:** Below 20% (yellow lower bound) the container may be severely over-requested, wasting cluster capacity. Between 30% and 70% is the green healthy range. At 70% (upper yellow) CPU consumption is climbing toward the limit — monitor closely. At 80% (red) the container is near its CPU limit; throttling is imminent and scaling or limit adjustment is required.

**Thresholds:** Red below 20%: extreme under-utilization relative to requests — likely over-provisioned. Yellow 20–30%: mild under-utilization. Green 30–70%: healthy operating range. Yellow 70–80%: high utilization approaching limit. Red above 80%: critical — near or at CPU throttle boundary.

### Panel 30: Memory Usage / Requests & Limits by container
**Type:** timeseries
**Query:** `sum(container_memory_working_set_bytes{namespace="$namespace", pod=~"$pod", image!="", cluster="$cluster"}) by (container) / sum(kube_pod_container_resource_requests{namespace="$namespace", pod=~"$pod", resource="memory", job=~"$job", cluster="$cluster"}) by (container)`

**What It Shows:** Time series showing, for each container, both (1) memory working set as a percentage of its memory request, and (2) memory working set as a percentage of its memory limit. Dual lines per container reveal whether the container is respecting its request budget and how close it is to the hard memory limit.

**When to Worry:** Below 20% (yellow lower bound) indicates the container's memory request is likely far too large relative to actual use, wasting node memory. Between 30% and 70% is the green healthy range. At 70% (upper yellow/amber) memory pressure is high relative to the request or limit — investigate for leaks. At 80% (red) the container is critically close to its memory limit and risks OOM termination.

**Thresholds:** Red below 20%: memory severely under-used relative to requests — over-provisioned. Yellow 20–30%: mild over-provisioning. Green 30–70%: healthy range. Amber (#EAB839) at 70%: elevated memory pressure. Red at 80%: critical — OOM kill risk is high.

### Panel 29: CPU Usage by container
**Type:** timeseries
**Query:** `sum(rate(container_cpu_usage_seconds_total{namespace="$namespace", pod=~"$pod", image!="", container!="", cluster="$cluster"}[$__rate_interval])) by (container, id)`

**What It Shows:** Time series of raw CPU core consumption (in CPU cores, not percentage) for each individual container within the selected pods. Each line represents the rate of CPU seconds consumed per wall-clock second for a specific container, allowing direct comparison of absolute CPU usage across containers.

**When to Worry:** There is no hard numeric threshold on what constitutes too much CPU in absolute terms without knowing the requests/limits, but the red threshold is set at 80 (likely 80 CPU cores in this context or 80% if the unit displays differently). Cross-reference with panels 50 and 48 to determine if raw usage is approaching limits. Sudden spikes or sustained growth in a specific container's CPU line warrant investigation for runaway processes or insufficient scaling.

**Thresholds:** Green from 0: normal CPU consumption. Red at 80: unusually high absolute CPU usage — correlate with CPU limits from the Resources by container table to assess throttle risk.

### Panel 51: Memory Usage by container
**Type:** timeseries
**Query:** `sum(container_memory_working_set_bytes{namespace="$namespace", pod=~"$pod", image!="", container!="", cluster="$cluster"}) by (container, id)`

**What It Shows:** Shows the current memory working set (active, non-reclaimable memory) in bytes for each container across the selected pods and namespace. The working set is summed per container label, giving a per-container memory consumption trend over time.

**When to Worry:** Investigate when container_memory_working_set_bytes for any container approaches or exceeds 80% of its configured memory limit. Sustained growth trends (even below the red threshold) may indicate a memory leak. At the red threshold (80.0), consider scaling the pod, raising the memory limit, or profiling the container for leaks.

**Thresholds:** Green (baseline, no lower bound): memory usage is within acceptable range. Red (≥80.0 bytes of the threshold scale): memory consumption is critically high, meaning the container is at risk of being OOMKilled by Kubernetes.

### Panel 59: CPU Throttled seconds by container
**Type:** timeseries
**Query:** `sum(rate(container_cpu_cfs_throttled_seconds_total{namespace="$namespace", pod=~"$pod", image!="", container!="", cluster="$cluster"}[$__rate_interval])) by (container)`

**What It Shows:** Shows the per-second rate of CPU throttling (in seconds) experienced by each container over the selected rate interval. CPU throttling occurs when a container exceeds its CPU limit and the kernel forces it to wait; a non-zero rate means the container is being actively throttled.

**When to Worry:** Investigate when the throttled seconds rate for any container reaches or exceeds 80.0 seconds/second (the red threshold), which indicates severe and sustained CPU throttling. Even values well below 80.0 that are consistently non-zero warrant attention, as throttling increases latency and degrades application responsiveness. Consider raising the CPU limit or optimizing the workload's CPU usage.

**Thresholds:** Green (baseline, no lower bound): little or no CPU throttling is occurring. Red (≥80.0 s): the container is being heavily throttled by the kernel CPU scheduler, posing a significant performance risk.

## Kubernetes

### How Panels Relate

These four panels form a progressive failure chain for container health. OOM events (panel 60) and container restarts (panel 61) often occur together — an OOM kill is one of the most common causes of restarts, so a spike in both panels for the same container strongly indicates a memory limit problem. Persistent restarts can escalate into a CrashLoopBackOff, which then surfaces in the Pods with Container Issues table (panel 63). Meanwhile, if a bad image is deployed to fix the crash, ImagePullBackOff may appear in panel 63 instead. Unscheduled pods (panel 64) represent a separate but related failure mode: if the cluster cannot schedule replacement pods after crashes, the effective available replicas drop further, compounding the impact of any issues seen in panels 60–63. Reviewing all four panels together gives a complete picture of whether containers are failing at runtime, at startup, or before they even reach a node.

### Panel 60: OOM Events by container
**Type:** timeseries
**Query:** `sum(increase(container_oom_events_total{namespace="${namespace}", pod=~"${pod}", container!="", cluster="$cluster"}[$__rate_interval])) by (container)`

**What It Shows:** Tracks the rate of Out-of-Memory (OOM) kill events per container within the selected namespace and pod, aggregated over the scrape interval. An OOM event means the kernel forcibly terminated the container because it exceeded its memory limit.

**When to Worry:** Investigate any container showing more than 0 OOM events per interval, as each event represents a crash. At 20 OOM events the panel turns yellow — review memory limits and recent heap usage. At 70 events it turns amber — escalate immediately and consider increasing memory limits or fixing memory leaks. At 80 events the panel turns red — the container is in a critical OOM loop and likely unavailable.

**Thresholds:** Yellow at 20: elevated OOM rate, begin investigation. Green step at 30 is a visual band only. Amber (#EAB839) at 70: severe repeated OOM kills. Red at 80: critical — container is continuously being killed by the OOM killer.

### Panel 61: Container Restarts by container
**Type:** timeseries
**Query:** `sum(increase(kube_pod_container_status_restarts_total{namespace="${namespace}", pod=~"${pod}", container!="", job=~"$job", cluster="$cluster"}[$__rate_interval])) by (container)`

**What It Shows:** Measures the increase in container restart count per container within the selected namespace and pod over the scrape interval, using kube_pod_container_status_restarts_total. Restarts can be caused by OOM kills, application crashes, liveness probe failures, or configuration errors.

**When to Worry:** Any non-zero restart rate warrants a log review. At 20 restarts per interval the panel turns yellow — check container logs for crash reasons. At 70 restarts the panel turns amber — the container is in a near-continuous restart loop, likely causing service degradation. At 80 restarts the panel turns red — treat as a CrashLoopBackOff-level incident and investigate root cause immediately.

**Thresholds:** Yellow at 20: frequent restarts, begin triage. Green band at 30 is a visual separator. Amber (#EAB839) at 70: near-continuous restarts, service impact likely. Red at 80: critical restart storm, immediate intervention required.

### Panel 63: Pods with Container Issues
**Type:** table
**Query:** `kube_pod_container_status_waiting_reason{reason=~"ErrImagePull|ImagePullBackOff|CrashLoopBackOff"} == 1`

**What It Shows:** Shows a point-in-time table of pods whose containers are stuck in a waiting state due to ErrImagePull, ImagePullBackOff, or CrashLoopBackOff. The query returns only rows where the condition equals 1 (active), so every row in this table represents a container currently unable to run.

**When to Worry:** Any single entry (value ≥ 1) turns the panel amber — identify the affected pod and reason column and act: for image pull errors check registry credentials and image tags; for CrashLoopBackOff check application logs. At 5 or more affected containers the panel turns red — a systemic issue such as a broken deployment, a bad image tag pushed cluster-wide, or a registry outage is likely.

**Thresholds:** Green below 1: no containers in a problem waiting state. Amber (#EAB839) at 1: at least one container is stuck, investigate immediately. Red at 5: five or more containers are affected, indicating a widespread deployment or registry problem.

### Panel 64: Unscheduled Pods
**Type:** table
**Query:** `kube_pod_status_scheduled{condition="false"} == 1`

**What It Shows:** Displays a table of pods whose scheduling status is 'false', meaning the Kubernetes scheduler has not yet placed them on a node. This can be caused by insufficient CPU or memory resources on any node, missing node selectors, taint/toleration mismatches, or PersistentVolumeClaim binding failures.

**When to Worry:** A single unscheduled pod (value ≥ 1) turns the panel amber — check kubectl describe pod for the scheduler's reason (e.g., Insufficient cpu, no matching node). At 5 or more unscheduled pods the panel turns red — the cluster is likely under-provisioned or there is a systemic scheduling configuration error; consider scaling the node pool or reviewing resource quotas.

**Thresholds:** Green below 1: all pods are scheduled. Amber (#EAB839) at 1: one or more pods cannot be placed, investigate node capacity and pod constraints. Red at 5: five or more pods are unscheduled, indicating a capacity or configuration crisis.

## Network

### How Panels Relate

These four panels form a layered view of network health. Panel 31 (Bandwidth) and Panel 34 (Packet Rate) together describe normal traffic volume — compare them to detect anomalies such as high packet rate with low bandwidth (many tiny packets) or high bandwidth with low packet rate (large bulk transfers). Panel 36 (Packets Dropped) and Panel 37 (Errors) are diagnostic escalation panels: if bandwidth or packet rate spikes in panels 31 or 34, check panels 36 and 37 to determine whether the traffic increase is causing resource exhaustion (drops) or hardware-level failures (errors). Drops with no errors point to software/buffer tuning; errors with or without drops point to the physical or virtual NIC layer and require node-level investigation.

### Panel 31: Network - Bandwidth
**Type:** timeseries
**Query:** `sum(rate(container_network_receive_bytes_total{namespace="$namespace", pod=~"$pod", cluster="$cluster"}[$__rate_interval]))`

**What It Shows:** Shows the rate of network bytes received (positive values) and transmitted (negative values) across all matching pods in the selected namespace and cluster, measured in binary bytes per second (e.g., KiB/s, MiB/s). The mirrored positive/negative layout makes it easy to compare inbound vs outbound traffic volume at a glance.

**When to Worry:** The red threshold is set at 80 bytes/s, which appears to be a placeholder — in practice, alert when sustained bandwidth consistently approaches the known NIC or CNI limit of your environment (e.g., 1 GiB/s for a 10 Gbps interface). Investigate if receive or transmit rates spike unexpectedly, grow steadily over time, or if transmit greatly exceeds receive without an obvious cause such as a data export job.

**Thresholds:** Green (0–80 binBps): normal operation. Red (≥80 binBps): the threshold value of 80 binBps is almost certainly a dashboard default placeholder and should be reconfigured to match the actual network capacity of your pods or nodes.

### Panel 34: Network - Packets Rate
**Type:** timeseries
**Query:** `sum(rate(container_network_receive_packets_total{namespace="$namespace", pod=~"$pod", cluster="$cluster"}[$__rate_interval]))`

**What It Shows:** Shows the rate of individual network packets received (positive) and transmitted (negative) per second across all matching pods. Unlike bandwidth, this metric counts packets regardless of size, making it useful for detecting high-frequency small-packet traffic patterns such as chatty protocols or connection storms.

**When to Worry:** The red threshold is set at 80 pps, which is likely a placeholder. Raise concern if the packet rate reaches levels that stress the kernel network stack or CNI plugin — for example, sustained rates above tens of thousands of pps on a single pod. Also investigate if packet rate is high while bandwidth (panel 31) is low, which can indicate many tiny packets and possible inefficiency or a scanning/flood pattern.

**Thresholds:** Green (0–80 pps): normal operation. Red (≥80 pps): the 80 pps threshold is a dashboard default placeholder and should be tuned to a meaningful limit for your workload, such as the expected steady-state packet rate plus a reasonable buffer.

### Panel 36: Network - Packets Dropped
**Type:** timeseries
**Query:** `sum(rate(container_network_receive_packets_dropped_total{namespace="$namespace", pod=~"$pod", cluster="$cluster"}[$__rate_interval]))`

**What It Shows:** Shows the rate of network packets dropped on receive (positive) and transmit (negative) per second across all matching pods. Dropped packets indicate the kernel or NIC could not process packets fast enough, or that buffers were exhausted, leading to silent data loss at the network layer.

**When to Worry:** Any sustained non-zero drop rate is a concern. Even 1–2 drops/s can indicate buffer pressure; persistent drops above 10 pps warrant immediate investigation. Check if CPU is saturated (causing receive drops), transmit queues are full, or if there is a resource limit on the pod's network interface. The red threshold of 80 pps is a placeholder — ideally alert at any value greater than 0 for sensitive workloads.

**Thresholds:** Green (0–80 pps): the threshold is a placeholder; in practice, even values near 0 should be investigated for drop-sensitive workloads. Red (≥80 pps): significant packet loss is occurring, likely causing retransmissions, latency spikes, or application errors.

### Panel 37: Network - Errors
**Type:** timeseries
**Query:** `sum(rate(container_network_receive_errors_total{namespace="$namespace", pod=~"$pod", cluster="$cluster"}[$__rate_interval]))`

**What It Shows:** Shows the rate of network errors on receive (positive) and transmit (negative) per second across all matching pods. These errors are reported by the network interface itself and indicate hardware-level or driver-level failures such as CRC errors, frame errors, or FIFO overruns — distinct from dropped packets, which are software buffer issues.

**When to Worry:** Network errors should be zero under normal conditions. Any non-zero error rate, even 1 error/s, is abnormal and suggests a hardware fault, a misconfigured MTU, a failing virtual NIC, or an underlying node network issue. Escalate to infrastructure or node-level investigation immediately if errors appear. The red threshold of 80 pps is a placeholder and should be set to alert at any value above 0.

**Thresholds:** Green (0–80 pps): the threshold is a placeholder; any error value above 0 is operationally significant. Red (≥80 pps): a high rate of NIC-level errors is occurring, indicating a serious network hardware or configuration problem that will degrade all traffic on the affected pod or node.

## Quick Reference: What to Check During an Incident

1. 1. Check 'Last Terminated Reason' and 'Last Terminated Exit Code' panels to immediately identify why the pod or its containers last stopped, distinguishing crashes (non-zero exit codes) from evictions or OOM kills.
2. 2. Review 'OOM Events by container' and 'Container Restarts by container' panels to determine if memory pressure is causing repeated container failures, and cross-reference with 'QOS Class' to assess eviction risk (BestEffort vs Guaranteed).
3. 3. Inspect 'CPU Usage / Requests & Limits by container' and 'CPU Throttled seconds by container' to identify if any container is being CPU-throttled due to limits being set too low relative to actual usage.
4. 4. Examine 'Memory Usage / Requests & Limits by container' alongside 'Total pod RAM Requests usage' and 'Total pod RAM Limits usage' to find containers approaching or exceeding their memory limits and at risk of OOM kill.
5. 5. Check 'Unscheduled Pods' and 'Running on' panels to confirm the pod is actually scheduled and placed on a healthy node; unscheduled pods indicate resource pressure or node selector/taint issues at the cluster level.
6. 6. Review 'Network - Packets Dropped' and 'Network - Errors' panels to rule out network-layer failures contributing to pod unresponsiveness, then check 'Network - Bandwidth' and 'Network - Packets Rate' for abnormal traffic spikes or drops.
7. 7. Correlate 'Pod IP' with 'Network - Bandwidth' and 'Network - Packets Rate' to confirm the pod is receiving and sending traffic as expected, validating that service routing to this pod is functioning correctly.
8. 8. Use 'Resources by container' to get a consolidated view of all containers' CPU and memory requests vs limits, then adjust resource specifications or escalate node capacity concerns based on findings from the previous steps.
