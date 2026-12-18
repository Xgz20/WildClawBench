"""Network topology and experiment configurations."""

MININET_EXPERIMENTS = {
    "linear10": {
        "type": "linear",
        "k": 10,
        "link_bw": 1000,
        "link_delay": 2.0,
    },
    "tree_2_3": {
        "type": "tree",
        "depth": 2,
        "fanout": 3,
        "link_bw": 1000,
        "link_delay": 1.0,
    },
    "iperf_linear5": {
        "type": "linear",
        "k": 5,
        "link_bw": 1000,
        "link_delay": 1.0,
    },
    "linear4_rtt": {
        "type": "linear",
        "k": 4,
        "link_bw": 1000,
        "link_delay": 2.0,
    },
}

WIFI_EXPERIMENTS = {
    "pathloss": {
        "freq_ghz": 2.4,
        "path_loss_exp": 3.0,
        "ref_distance_m": 1.0,
        "test_distance_m": 50.0,
        "tx_power_dbm": 20.0,
    },
    "signal_strength": {
        "freq_ghz": 2.4,
        "path_loss_exp": 3.0,
        "ref_distance_m": 1.0,
        "tx_power_dbm": 20.0,
        "test_distance_m": 100.0,
    },
    "association": {
        "freq_ghz": 2.4,
        "path_loss_exp": 3.0,
        "tx_power_dbm": 20.0,
        "min_rssi_dbm": -80.0,
        "num_stations": 10,
        "distances": [10, 30, 50, 70, 90, 110, 130, 150, 170, 190],
    },
    "mobility": {
        "area_width": 200.0,
        "area_height": 200.0,
        "ap_positions": [(50.0, 100.0), (150.0, 100.0)],
        "num_steps": 500,
        "speed_range": (1.0, 5.0),
        "pause_time": 0,
        "seed": 42,
        "freq_ghz": 2.4,
        "path_loss_exp": 3.0,
        "tx_power_dbm": 20.0,
        "min_rssi_dbm": -75.0,
    },
}

CONTAINERNET_EXPERIMENTS = {
    "sfc_chain": {
        "num_vnfs": 3,
        "link_bw": 1000,
        "link_delay": 0.5,
        "vnf_processing_delay": 1.0,
        "vnf_overhead_pct": 5.0,
    },
    "resource_fairness": {
        "num_containers": 4,
        "cpu_shares": [1024, 512, 256, 256],
        "total_bw": 1000,
    },
    "hybrid_topology": {
        "num_regular_hosts": 2,
        "num_docker_hosts": 3,
        "num_switches": 2,
    },
}
