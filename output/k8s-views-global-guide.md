# Kubernetes / Views / Pods

**Purpose:** This dashboard provides a detailed view of individual pod metrics within a Kubernetes cluster, enabling users to monitor resource usage, performance, and health of specific pods. It is designed for use with kube-prometheus-stack and leverages modern Grafana features for an enhanced observability experience.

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

All panels in this row are informational metadata panels sourced primarily from kube_pod_info and related kube_pod_status metrics for the selected pod. Panels 2, 33, 41, and 52 provide static scheduling and identity context (creator, node, IP, priority), while panels 53, 56, and 57 shift toward runtime health signals — QOS class determines eviction vulnerability, and the last-terminated-reason and exit-code panels together tell a concise story of whether the pod has experienced recent failures. When panel 56 turns red (a termination reason exists) and panel 57 simultaneously shows a non-zero exit code, cross-reference panel 33 (the node it ran on) to check for node-level resource pressure and panel 53 (QOS class) to assess whether BestEffort or Burstable classification made it an eviction target.

### Panel 2: Created by
**Type:** stat
**Query:** `kube_pod_info{namespace="$namespace", pod="$pod", cluster="$cluster"}`

**What It Shows:** Displays metadata about the pod using kube_pod_info, specifically surfacing the 'created_by' label to show which controller or resource (e.g., a ReplicaSet, DaemonSet, or StatefulSet) created this pod.

**When to Worry:** This is an informational panel with a white threshold only, meaning it never changes color to signal a problem. Worry if the field is empty or shows 'none', which may indicate an orphaned pod not managed by any controller.

**Thresholds:** A single white threshold means the panel always renders in white regardless of value — it is purely informational with no alerting intent.

### Panel 33: Running on
**Type:** stat
**Query:** `kube_pod_info{namespace="$namespace", pod="$pod", cluster="$cluster"}`

**What It Shows:** Uses kube_pod_info to display the node name on which this pod is currently scheduled and running, pulled from the 'node' label of the metric.

**When to Worry:** Purely informational with a white threshold only. Concern arises if the field is blank, which would indicate the pod has not been scheduled to any node, suggesting a scheduling failure or pending state.

**Thresholds:** A single white threshold means the panel always renders in white regardless of value — it is purely informational with no alerting intent.

### Panel 41: Pod IP
**Type:** stat
**Query:** `kube_pod_info{namespace="$namespace", pod="$pod", cluster="$cluster"}`

**What It Shows:** Uses kube_pod_info to display the IP address assigned to the pod, taken from the 'pod_ip' label of the metric.

**When to Worry:** Purely informational with a white threshold only. If the IP field is empty, the pod has not yet received an IP from the CNI plugin, which may indicate a networking or scheduling issue.

**Thresholds:** A single white threshold means the panel always renders in white regardless of value — it is purely informational with no alerting intent.

### Panel 52: Priority Class
**Type:** stat
**Query:** `kube_pod_info{namespace="$namespace", pod="$pod", priority_class!="", cluster="$cluster"}`

**What It Shows:** Uses kube_pod_info filtered to only pods where priority_class is not empty, displaying the PriorityClass assigned to this pod, which determines its scheduling priority and eviction order relative to other pods.

**When to Worry:** Purely informational with a white threshold only. If the panel shows no data, the pod has no PriorityClass assigned, meaning it will be treated as lowest priority and is more susceptible to eviction under resource pressure.

**Thresholds:** A single white threshold means the panel always renders in white regardless of value — it is purely informational with no alerting intent.

### Panel 53: QOS Class
**Type:** stat
**Query:** `kube_pod_status_qos_class{namespace="$namespace", pod="$pod", cluster="$cluster"} > 0`

**What It Shows:** Uses kube_pod_status_qos_class filtered to values greater than 0 to display the Quality of Service class of the pod. Kubernetes assigns QOS classes of Guaranteed, Burstable, or BestEffort based on resource requests and limits configuration.

**When to Worry:** The panel has a green threshold, meaning any value displays green. No immediate alert is triggered by color, but if the QOS class shows BestEffort, the pod has no resource requests or limits and is the first candidate for eviction under node memory pressure.

**Thresholds:** Green threshold starting at the base value means any detected QOS class value renders green — the panel signals health by presence of data, not by numeric escalation.

### Panel 56: Last Terminated Reason
**Type:** stat
**Query:** `kube_pod_container_status_last_terminated_reason{namespace="$namespace", pod="$pod", cluster="$cluster"}`

**What It Shows:** Uses kube_pod_container_status_last_terminated_reason to display the reason string (e.g., OOMKilled, Error, Completed) explaining why a container in this pod last terminated.

**When to Worry:** The threshold turns red at a value of 1.0. Since this metric uses label values rather than numeric escalation, a value of 1 means a termination reason is present and active. A red state means a container recently terminated abnormally — investigate immediately if the reason is OOMKilled (increase memory limits) or Error (check container logs).

**Thresholds:** Text color at the base (no numeric threshold) renders neutrally; red at 1.0 means any active last-terminated-reason record triggers a red alert, signaling a recent abnormal container exit.

### Panel 57: Last Terminated Exit Code
**Type:** stat
**Query:** `kube_pod_container_status_last_terminated_exitcode{namespace="$namespace", pod="$pod", cluster="$cluster"}`

**What It Shows:** Uses kube_pod_container_status_last_terminated_exitcode to display the numeric exit code from the last container termination. Exit code 0 means clean exit; non-zero codes indicate errors (e.g., exit code 1 is a general error, exit code 137 means OOMKill or SIGKILL).

**When to Worry:** Red threshold activates at 1.0, meaning any non-zero exit code turns the panel red and indicates an abnormal termination requiring investigation. A yellow (#EAB839) threshold at 2.0 distinguishes exit code 2 and above as a specific warning tier, though in practice exit codes above 1 often indicate misuse of shell built-ins or specific application error categories — check application logs for the exact cause.

**Thresholds:** Text color at the base renders neutrally for exit code 0 (clean exit); red at 1.0 flags any non-zero exit code as an error; #EAB839 (yellow) at 2.0 provides a secondary color tier for exit codes of 2 or higher, allowing visual distinction between a general error (code 1) and more specific error categories (code 2+).

## Resources

### How Panels Relate

The four gauges (panels 39, 48, 40, 49) provide an instant aggregate health snapshot — if any gauge is red or yellow, the table (panel 38) identifies which specific container is responsible. The two percentage time-series (panels 50 and 30) then reveal whether the problem is a persistent trend or a transient spike, and whether it is the requests or the limits ratio that is breached. The raw CPU time-series (panel 29) provides the absolute core count to validate that percentage spikes are real consumption events rather than artefacts of very small denominators. Together, the row enables a drill-down workflow: aggregate gauges → container-level table → time-series trends → raw values.

### Panel 39: Total pod CPU Requests usage
**Type:** gauge
**Query:** `sum(rate(container_cpu_usage_seconds_total{namespace="$namespace", pod=~"$pod", image!="", cluster="$cluster"}[$__rate_interval])) / sum(kube_pod_container_resource_requests{namespace="$namespace", pod=~"$pod", resource="cpu", job=~"$job", cluster="$cluster"})`

**What It Shows:** Shows the total CPU actually consumed by all selected pods expressed as a percentage of the total CPU that those pods have requested. It divides the measured CPU rate (in cores) by the sum of all container CPU request values, giving a single gauge of how hard the workload is pressing against its requested allocation.

**When to Worry:** At 60% utilisation the gauge turns yellow — the workload is consistently using more than half of what it asked for and may be under-requested. At 75% the gauge turns red — the workload is very close to its requested CPU ceiling, risking CPU throttling or noisy-neighbour impact; review and raise requests or scale out.

**Thresholds:** Green below 60%: healthy headroom. Yellow at 60%: approaching request limit, consider tuning. Red at 75%: critically over-utilising requests, immediate action recommended.

### Panel 48: Total pod CPU Limits usage
**Type:** gauge
**Query:** `sum(rate(container_cpu_usage_seconds_total{namespace="$namespace", pod=~"$pod", image!="", cluster="$cluster"}[$__rate_interval])) / sum(kube_pod_container_resource_limits{namespace="$namespace", pod=~"$pod", resource="cpu", job=~"$job", cluster="$cluster"})`

**What It Shows:** Shows the total CPU consumed by all selected pods as a percentage of the total CPU limit set on those pods. Unlike the requests gauge, limits represent the hard ceiling the kernel enforces; exceeding it causes CPU throttling.

**When to Worry:** Yellow triggers at 60% of the limit — the workload is already using most of the hard ceiling. Red triggers at 75% — the workload is at high risk of active CPU throttling, which will cause latency spikes; raise limits or reduce load immediately.

**Thresholds:** Green below 60%: acceptable distance from the hard limit. Yellow at 60%: throttling risk growing. Red at 75%: throttling likely occurring; urgent intervention needed.

### Panel 40: Total pod RAM Requests usage
**Type:** gauge
**Query:** `sum(container_memory_working_set_bytes{namespace="$namespace", pod=~"$pod", image!="", cluster="$cluster"}) / sum(kube_pod_container_resource_requests{namespace="$namespace", pod=~"$pod", resource="memory", job=~"$job", cluster="$cluster"})`

**What It Shows:** Shows the total working-set memory consumed by all selected pods as a percentage of their combined memory requests. Working-set memory includes anonymous and file-backed pages that cannot be evicted, giving the most accurate picture of real memory pressure against what was requested.

**When to Worry:** Yellow triggers at 80% of memory requests — the workload is well above its requested footprint and will pressure the scheduler. Red triggers at 99% — the workload has nearly exhausted its request allocation and OOMKill risk is elevated; increase memory requests or investigate leaks.

**Thresholds:** Blue below 80%: memory usage within safe bounds. Yellow at 80%: substantially over-requested amount, revisit requests. Red at 99%: near-OOM territory, act immediately.

### Panel 49: Total pod RAM Limits usage
**Type:** gauge
**Query:** `sum(container_memory_working_set_bytes{namespace="$namespace", pod=~"$pod", image!="", cluster="$cluster"}) / sum(kube_pod_container_resource_limits{namespace="$namespace", pod=~"$pod", resource="memory", job=~"$job", cluster="$cluster"}) `

**What It Shows:** Shows the total working-set memory consumed by all selected pods as a percentage of their combined memory limits. Memory limits are the hard boundary enforced by the kernel's OOM killer; exceeding them kills the container.

**When to Worry:** Yellow triggers at 60% of the limit — more than half the hard memory ceiling is consumed. Red triggers at 75% — the workload is approaching the OOMKill boundary; increase limits or reduce memory usage before containers are killed.

**Thresholds:** Green below 60%: comfortable distance from OOM boundary. Yellow at 60%: elevated risk, monitor closely. Red at 75%: OOMKill imminent, take action now.

### Panel 38: Resources by container
**Type:** table
**Query:** `sum(kube_pod_container_resource_requests{namespace="$namespace", pod=~"$pod", resource="cpu", job=~"$job", cluster="$cluster"}) by (container)`

**What It Shows:** A per-container breakdown table showing, for each container: CPU requests, CPU limits, memory requests, memory limits, current CPU usage rate, and current memory working-set bytes. This gives a side-by-side comparison of configured resources versus actual consumption at the individual container level.

**When to Worry:** No automated thresholds fire on this table, but any container whose actual CPU usage approaches its CPU limit or whose memory working-set approaches its memory limit should be flagged manually. Use this table to identify which specific container within a multi-container pod is driving the aggregate gauge readings above 60–75%.

### Panel 50: CPU Usage / Requests & Limits by container
**Type:** timeseries
**Query:** `sum(rate(container_cpu_usage_seconds_total{namespace="$namespace", pod=~"$pod", image!="", cluster="$cluster"}[$__rate_interval])) by (container) / sum(kube_pod_container_resource_requests{namespace="$namespace", pod=~"$pod", resource="cpu", job=~"$job", cluster="$cluster"}) by (container)`

**What It Shows:** A time-series chart plotting, per container, two ratios: actual CPU usage divided by CPU requests, and actual CPU usage divided by CPU limits. Each container produces two lines, making it easy to spot which containers are over-using or under-using their allocated CPU across time.

**When to Worry:** Below 20% (yellow) the container is significantly under-utilising its CPU allocation — requests may be set too high. Between 30% and 70% is the green safe band. Above 70% (yellow again) the container is consuming most of its allocation. Above 80% (red) the container is at serious risk of CPU throttling; investigate and either raise limits or reduce load.

**Thresholds:** Red below 20%: severe under-utilisation, over-provisioned. Yellow 20–30%: mild under-utilisation. Green 30–70%: healthy operating range. Yellow 70–80%: approaching limit, watch closely. Red above 80%: throttling risk, act immediately.

### Panel 30: Memory Usage / Requests & Limits by container
**Type:** timeseries
**Query:** `sum(container_memory_working_set_bytes{namespace="$namespace", pod=~"$pod", image!="", cluster="$cluster"}) by (container) / sum(kube_pod_container_resource_requests{namespace="$namespace", pod=~"$pod", resource="memory", job=~"$job", cluster="$cluster"}) by (container)`

**What It Shows:** A time-series chart plotting, per container, two ratios: memory working-set divided by memory requests, and memory working-set divided by memory limits. This reveals whether individual containers are memory-efficient or are creeping toward their configured boundaries over time.

**When to Worry:** Below 20% (yellow) indicates significant over-provisioning of memory. Between 30% and 70% is the safe green band. Above 70% (amber/yellow) the container is consuming most of its requested or limited memory. Above 80% (red) OOMKill risk is high for whichever ratio is breached — raise limits immediately or investigate memory leaks.

**Thresholds:** Red below 20%: memory severely over-provisioned. Yellow 20–30%: mild over-provisioning. Green 30–70%: healthy operating range. Amber (#EAB839) at 70%: approaching boundary, monitor closely. Red above 80%: OOMKill risk elevated, immediate action required.

### Panel 29: CPU Usage by container
**Type:** timeseries
**Query:** `sum(rate(container_cpu_usage_seconds_total{namespace="$namespace", pod=~"$pod", image!="", container!="", cluster="$cluster"}[$__rate_interval])) by (container, id)`

**What It Shows:** A time-series chart showing the raw CPU usage rate in cores (not a percentage) for each individual container. This is the absolute consumption figure before any comparison to requests or limits, useful for spotting sudden spikes, runaway processes, or gradual growth trends per container.

**When to Worry:** The red threshold fires at 80 cores (or 80 CPU units as configured), which in most environments represents an extreme spike and indicates a runaway workload. More practically, watch for any container whose CPU core usage grows steadily over time or spikes abruptly — correlate with panels 50 and 48 to determine whether that usage is pushing against limits and causing throttling.

**Thresholds:** Green from 0: normal operating range. Red at 80 CPU units: abnormally high raw CPU consumption, investigate immediately for runaway processes or misconfigured workloads.

### Panel 51: Memory Usage by container
**Type:** timeseries
**Query:** `sum(container_memory_working_set_bytes{namespace="$namespace", pod=~"$pod", image!="", container!="", cluster="$cluster"}) by (container, id)`

**What It Shows:** Shows the current memory working set (active memory pages in use, excluding swappable pages) for each container in the selected namespace and pod, summed per container. The working set reflects the memory the kernel cannot reclaim and is the primary metric Kubernetes uses for OOM decisions.

**When to Worry:** Alert when container_memory_working_set_bytes for any container crosses 80% of its configured memory limit. At that level the container is at serious risk of being OOM-killed by Kubernetes; investigate memory leaks, increase the container memory limit, or reduce workload pressure before it hits 100%.

**Thresholds:** Green (below 80 bytes-equivalent threshold) indicates safe memory usage; red at 80.0 signals a critical high-memory condition. Note: the threshold of 80.0 appears to be set as a raw byte value in the panel config but is intended as a utilization signal — in practice, treat sustained high absolute values relative to your container memory limit as the real alert trigger.

### Panel 59: CPU Throttled seconds by container
**Type:** timeseries
**Query:** `sum(rate(container_cpu_cfs_throttled_seconds_total{namespace="$namespace", pod=~"$pod", image!="", container!="", cluster="$cluster"}[$__rate_interval])) by (container)`

**What It Shows:** Shows the per-second rate of CPU throttled time (in seconds) accumulated for each container over the selected rate interval. CPU throttling occurs when a container exceeds its configured CPU limit (cpu.limits), causing the kernel's Completely Fair Scheduler to delay execution. A non-zero value means the container is being CPU-starved.

**When to Worry:** Alert when the throttled seconds rate for any container reaches or exceeds 80.0 seconds per second, meaning the container is spending the vast majority of its time being throttled rather than running. Even lower sustained values (e.g., >0.1 s/s) indicate meaningful performance degradation; investigate by raising cpu.limits, optimizing application CPU usage, or distributing load across more replicas.

**Thresholds:** Green (below 80.0 s/s) indicates acceptable or no throttling; red at 80.0 s/s signals severe and sustained CPU throttling that will directly impact application latency and throughput.

## Kubernetes

### How Panels Relate

These four panels form a complete Kubernetes pod health picture. Panel 64 (Unscheduled Pods) is the earliest signal — pods that never start cannot restart or OOM. Panel 63 (Pods with Container Issues) catches pods that do start but immediately fail due to image or crash problems. Panel 61 (Container Restarts) tracks containers that start successfully but keep dying, and panel 60 (OOM Events) narrows down whether those restarts are specifically memory-driven. A healthy cluster shows zeros across all four; a spike in OOM events (panel 60) correlating with a spike in restarts (panel 61) strongly indicates memory limits need to be raised, while restarts without OOM events point to application crashes or failed liveness probes instead.

### Panel 60: OOM Events by container
**Type:** timeseries
**Query:** `sum(increase(container_oom_events_total{namespace="${namespace}", pod=~"${pod}", container!="", cluster="$cluster"}[$__rate_interval])) by (container)`

**What It Shows:** Tracks the rate of Out-Of-Memory (OOM) kill events per container within the selected namespace and pod. Each line represents a container and shows how many times the Linux kernel killed that container due to exceeding its memory limit within each rate interval.

**When to Worry:** Yellow alert triggers at 20 OOM events, indicating memory pressure worth investigating. At 70 events (#EAB839) the container is being killed frequently and likely needs its memory limit raised or a memory leak fixed. At 80 OOM events the situation is critical and the container is almost certainly unavailable to users. Any OOM event in a production workload should prompt a review of memory limits and heap usage.

**Thresholds:** Yellow=20 (early warning, investigate memory usage), Green=30 (counter-intuitive step in threshold ladder, treat as still-elevated), #EAB839=70 (high frequency kills, service likely degraded), Red=80 (critical, container is being continuously killed).

### Panel 61: Container Restarts by container
**Type:** timeseries
**Query:** `sum(increase(kube_pod_container_status_restarts_total{namespace="${namespace}", pod=~"${pod}", container!="", job=~"$job", cluster="$cluster"}[$__rate_interval])) by (container)`

**What It Shows:** Shows the rate of container restart events per container using the kube_pod_container_status_restarts_total counter. Each line represents a distinct container and reflects how many times Kubernetes restarted it (due to OOM kills, process crashes, liveness probe failures, etc.) within each rate interval.

**When to Worry:** Yellow at 20 restarts signals an unstable container that should be examined immediately — check logs for crash reasons. At 70 restarts (#EAB839) the container is in a near-CrashLoopBackOff state and is almost certainly not serving traffic reliably. At 80 restarts the situation is critical and requires immediate intervention such as a rollback or hotfix. Even a single unexpected restart in a stateful workload warrants investigation.

**Thresholds:** Yellow=20 (elevated restart rate, investigate logs), Green=30 (still elevated despite color name), #EAB839=70 (severe instability, service likely impacted), Red=80 (critical crash loop, immediate action required).

### Panel 63: Pods with Container Issues
**Type:** table
**Query:** `kube_pod_container_status_waiting_reason{reason=~"ErrImagePull|ImagePullBackOff|CrashLoopBackOff"} == 1`

**What It Shows:** A table listing every pod container currently stuck in a waiting state for one of three specific reasons: ErrImagePull (image registry unreachable or wrong credentials), ImagePullBackOff (Kubernetes has given up retrying the image pull), or CrashLoopBackOff (container keeps crashing and Kubernetes is backing off restarts). Only rows where the metric equals 1 (actively in that state) are shown.

**When to Worry:** Any single affected container (#EAB839 threshold=1) means a pod is completely non-functional and needs immediate attention — verify image tags, registry credentials, or check crash logs with kubectl logs. At 5 or more containers (Red threshold=5) a widespread outage or bad deployment is underway and should trigger an incident response. Even 1 CrashLoopBackOff container in production is a P1 concern.

**Thresholds:** Green=0 (no affected containers, healthy), #EAB839=1 (at least one container is stuck, investigate immediately), Red=5 (widespread failure, likely a bad rollout or registry outage).

### Panel 64: Unscheduled Pods
**Type:** table
**Query:** `kube_pod_status_scheduled{condition="false"} == 1`

**What It Shows:** A table listing every pod that Kubernetes has not yet successfully scheduled onto a node (kube_pod_status_scheduled with condition=false equals 1). This indicates pods sitting in Pending state, typically due to insufficient cluster resources (CPU, memory, GPU), missing node selectors, taints/tolerations mismatches, or PVC binding failures.

**When to Worry:** Even 1 unscheduled pod (#EAB839 threshold=1) means capacity or configuration is mismatched — check kubectl describe pod for the scheduling failure reason. At 5 or more unscheduled pods (Red threshold=5) a significant scaling or deployment event is blocked, likely requiring node pool expansion, cluster autoscaler investigation, or a configuration fix. Unscheduled pods do not serve traffic at all.

**Thresholds:** Green=0 (all pods scheduled normally), #EAB839=1 (at least one pod cannot be placed, investigate node resources and pod spec), Red=5 (multiple pods blocked, cluster capacity or configuration issue requires urgent action).

## Network

### How Panels Relate

These four panels form a complete picture of pod network health by layering volume, rate, and fault metrics. Panel 31 (Bandwidth) and Panel 34 (Packet Rate) together reveal traffic patterns — high bandwidth with low packet rate means large transfers (expected for storage or streaming workloads), while low bandwidth with high packet rate suggests chatty small-message protocols or a packet flood. Panel 36 (Packets Dropped) explains why throughput may be lower than expected even when bandwidth and packet rates look healthy — drops cause TCP retransmissions that reduce effective throughput. Panel 37 (Errors) sits at a lower level still: if errors are non-zero, they will drive drops and reduced throughput in panels 36, 31, and 34. The diagnostic sequence should therefore be: see a throughput problem in panel 31 → check packet rate in panel 34 → check drops in panel 36 → check errors in panel 37 to find the root cause.

### Panel 31: Network - Bandwidth
**Type:** timeseries
**Query:** `sum(rate(container_network_receive_bytes_total{namespace="$namespace", pod=~"$pod", cluster="$cluster"}[$__rate_interval]))`

**What It Shows:** Shows the rate of bytes received (positive values) and transmitted (negative values) across all matching pods in the selected namespace and cluster, measured in binary bytes per second (e.g., KiB/s, MiB/s). The mirrored positive/negative layout makes it easy to compare inbound vs outbound traffic volumes at a glance.

**When to Worry:** Investigate when bandwidth consistently reaches or exceeds 80 bytes per second (the red threshold). In practice, watch for sudden spikes or sustained saturation approaching your network interface capacity, asymmetric traffic that suggests a one-sided flood or data exfiltration, or a complete drop to zero indicating a pod networking failure.

**Thresholds:** The red threshold is set at 80.0 binBps. Because this is a raw byte-rate metric, this specific value is almost certainly a placeholder — real alerts should be calibrated to your node's NIC capacity (e.g., flag at 800 MiB/s for a 1 GbE link).

### Panel 34: Network - Packets Rate
**Type:** timeseries
**Query:** `sum(rate(container_network_receive_packets_total{namespace="$namespace", pod=~"$pod", cluster="$cluster"}[$__rate_interval]))`

**What It Shows:** Shows the rate of network packets received (positive) and transmitted (negative) per second across all matching pods. While panel 31 tracks volume in bytes, this panel tracks packet count rate (pps), which can reveal protocol-level issues even when byte volumes appear normal — for example, many tiny packets causing CPU overhead.

**When to Worry:** Investigate when the packet rate reaches or exceeds 80 pps (the red threshold). Watch for abnormally high packet rates with low byte throughput (small-packet floods or SYN floods), or a sudden drop to 0 pps when traffic is expected, which may indicate a network policy or routing misconfiguration.

**Thresholds:** The red threshold is set at 80.0 pps. This value is likely a placeholder; production thresholds should reflect your workload's expected baseline — for example, alerting at 500,000 pps on a high-traffic service.

### Panel 36: Network - Packets Dropped
**Type:** timeseries
**Query:** `sum(rate(container_network_receive_packets_dropped_total{namespace="$namespace", pod=~"$pod", cluster="$cluster"}[$__rate_interval]))`

**What It Shows:** Shows the rate of packets that were dropped on receive (positive) and transmit (negative) sides per second. Dropped packets occur when the kernel or network driver discards packets before they can be processed or sent, often due to buffer overflows, resource exhaustion, or misconfigured queue limits.

**When to Worry:** Any non-zero drop rate is a concern. Investigate immediately if the dropped-packet rate reaches 80 pps (the red threshold), but even sustained drops of 1–5 pps can indicate buffer saturation or a misconfigured ring buffer. Transmit drops often point to egress congestion or QoS limits; receive drops suggest the pod or node cannot process incoming packets fast enough.

**Thresholds:** The red threshold is set at 80.0 pps. Unlike bandwidth or packet-rate panels, even small non-zero values here are operationally significant. The threshold should ideally be set much lower — near 0 pps — since dropped packets directly cause retransmissions, latency spikes, and degraded application throughput.

### Panel 37: Network - Errors
**Type:** timeseries
**Query:** `sum(rate(container_network_receive_errors_total{namespace="$namespace", pod=~"$pod", cluster="$cluster"}[$__rate_interval]))`

**What It Shows:** Shows the rate of network errors on receive (positive) and transmit (negative) sides per second. Errors are distinct from drops — they represent corrupted frames, CRC failures, hardware faults, or driver-level problems rather than queue overflow. This panel helps distinguish software capacity issues (drops) from hardware or link-layer problems (errors).

**When to Worry:** Any non-zero error rate warrants investigation; escalate immediately if it reaches 80 pps (the red threshold). Even 1–2 errors per second can indicate a degraded NIC, a bad cable or switch port, a driver bug, or MTU misconfiguration. Sustained transmit errors often indicate an overloaded or misconfigured NIC; sustained receive errors may indicate physical link problems or VLAN mismatches.

**Thresholds:** The red threshold is set at 80.0 pps. As with packet drops, the practical alert threshold should be much closer to 0 pps, since any consistent network error rate signals a hardware or configuration fault that will degrade reliability.

## Quick Reference: What to Check During an Incident

1. 1. Check 'Last Terminated Reason' and 'Last Terminated Exit Code' panels to determine if containers are crash-looping or being OOM-killed, then cross-reference 'Container Restarts by container' for frequency and pattern.
2. 2. Review 'QOS Class' and 'Priority Class' panels to assess scheduling risk, then check 'Unscheduled Pods' to confirm whether resource pressure is preventing pods from being placed on nodes.
3. 3. Examine 'Total pod CPU Requests/Limits usage' and 'Total pod RAM Requests/Limits usage' stat panels for overall resource saturation, then drill into 'CPU Usage / Requests & Limits by container' and 'Memory Usage / Requests & Limits by container' to isolate the offending container.
4. 4. Inspect 'CPU Throttled seconds by container' to identify containers being throttled due to CPU limit breaches, and 'OOM Events by container' to confirm memory-related kills that may not yet show as restarts.
5. 5. Use 'Running on' and 'Pod IP' panels to identify the specific node and network identity of the affected pod, then correlate with 'Resources by container' to determine if the issue is node-scoped or pod-scoped.
6. 6. Investigate 'Network - Bandwidth' and 'Network - Packets Rate' panels for unexpected traffic spikes or drops, then check 'Network - Packets Dropped' and 'Network - Errors' to rule out network-layer failures contributing to the incident.
7. 7. Review 'Pods with Container Issues' panel for a consolidated view of all affected containers across the namespace, and confirm 'Created by' to identify the owning controller (Deployment, StatefulSet, DaemonSet) for escalation or rollback action.
