
import numpy as np
import matplotlib.pyplot as plt

from qiskit import QuantumCircuit
from qiskit_aer import AerSimulator


# Initialize quantum simulator
simulator = AerSimulator()


# -----------------------------------
# 1. ALICE: PREPARE QUANTUM STATES
# -----------------------------------

def prepare_qubit(qc, bit, basis):

    if basis == 0:                 # Z basis
        if bit == 1:
            qc.x(0)

    else:                          # X basis
        qc.h(0)

        if bit == 1:
            qc.z(0)

    return qc


# -----------------------------------
# 2. MEASURE QUANTUM STATES
# -----------------------------------

def measure_qubit(qc, basis):

    if basis == 1:                 # X basis
        qc.h(0)

    qc.measure(0, 0)

    return qc


# -----------------------------------
# 3. RUN QUANTUM CIRCUITS
# -----------------------------------

def run_circuits(circuits):

    if len(circuits) == 0:
        return np.array([], dtype=int)

    result = simulator.run(
        circuits,
        shots=1
    ).result()

    measurements = []

    for i in range(len(circuits)):

        counts = result.get_counts(i)

        bit = int(next(iter(counts.keys())))

        measurements.append(bit)

    return np.array(measurements)


# -----------------------------------
# 4. BB84 PROTOCOL
# -----------------------------------

def run_bb84(number_of_bits=1024,
             eve_probability=0.0,
             threshold=0.11,
             seed=None):

    rng = np.random.default_rng(seed)

    # Alice generates random bits and bases
    alice_bits = rng.integers(0, 2, number_of_bits)

    alice_bases = rng.integers(0, 2, number_of_bits)

    # Bob chooses random measurement bases
    bob_bases = rng.integers(0, 2, number_of_bits)


    # -----------------------------------
    # EVE: INTERCEPT AND RESEND
    # -----------------------------------

    intercepted = rng.random(number_of_bits) < eve_probability

    eve_bases = rng.integers(0, 2, number_of_bits)

    eve_bits = np.zeros(number_of_bits, dtype=int)

    intercepted_indices = np.where(intercepted)[0]

    # Eve measures intercepted qubits
    eve_circuits = []

    for i in intercepted_indices:

        qc = QuantumCircuit(1, 1)

        prepare_qubit(
            qc,
            int(alice_bits[i]),
            int(alice_bases[i])
        )

        measure_qubit(
            qc,
            int(eve_bases[i])
        )

        eve_circuits.append(qc)

    # Obtain Eve's measurement results
    measured_eve_bits = run_circuits(eve_circuits)

    eve_bits[intercepted_indices] = measured_eve_bits


    # -----------------------------------
    # BOB: RECEIVE AND MEASURE
    # -----------------------------------

    bob_circuits = []

    for i in range(number_of_bits):

        qc = QuantumCircuit(1, 1)

        if intercepted[i]:

            # Eve sends a newly prepared state
            prepare_qubit(
                qc,
                int(eve_bits[i]),
                int(eve_bases[i])
            )

        else:

            # Direct transmission from Alice
            prepare_qubit(
                qc,
                int(alice_bits[i]),
                int(alice_bases[i])
            )

        measure_qubit(
            qc,
            int(bob_bases[i])
        )

        bob_circuits.append(qc)

    bob_bits = run_circuits(bob_circuits)


    # -----------------------------------
    # 5. BASIS RECONCILIATION
    # -----------------------------------

    matching_bases = alice_bases == bob_bases

    alice_sifted = alice_bits[matching_bases]

    bob_sifted = bob_bits[matching_bases]


    # -----------------------------------
    # 6. QBER CALCULATION
    # -----------------------------------

    key_length = len(alice_sifted)

    if key_length == 0:
        raise ValueError("No matching bases. Increase number of bits.")

    # Randomly select 25% of sifted bits for testing
    test_size = max(1, int(0.25 * key_length))

    test_indices = rng.choice(
        key_length,
        size=test_size,
        replace=False
    )

    errors = np.sum(
        alice_sifted[test_indices] != bob_sifted[test_indices]
    )

    qber = errors / test_size

    # Remove publicly revealed test bits
    remaining = np.ones(key_length, dtype=bool)

    remaining[test_indices] = False

    alice_candidate = alice_sifted[remaining]

    bob_candidate = bob_sifted[remaining]


    # -----------------------------------
    # 7. SECURITY ANALYSIS
    # -----------------------------------

    secure = qber <= threshold

    return {
        "alice_bits": alice_bits,
        "bob_bits": bob_bits,
        "alice_bases": alice_bases,
        "bob_bases": bob_bases,
        "matching_bases": matching_bases,
        "alice_key": alice_sifted,
        "bob_key": bob_sifted,
        "qber": qber,
        "errors": errors,
        "test_size": test_size,
        "intercepted": intercepted.sum(),
        "candidate_alice": alice_candidate,
        "candidate_bob": bob_candidate,
        "secure": secure
    }


# -----------------------------------
# 8. DISPLAY RESULTS
# -----------------------------------

def display_results(result, title):

    print("\n" + "=" * 45)
    print(title)
    print("=" * 45)

    print("Transmitted bits:", len(result["alice_bits"]))

    print("Intercepted bits:", result["intercepted"])

    print("Matching bases:", len(result["alice_key"]))

    print("Tested bits:", result["test_size"])

    print("Detected errors:", result["errors"])

    print("QBER:", round(result["qber"] * 100, 2), "%")

    if result["secure"]:

        print("\nSTATUS: LOW OBSERVED ERROR RATE")

        print("Candidate key (Alice):",
              "".join(map(str, result["candidate_alice"])))

        print("Candidate key (Bob):",
              "".join(map(str, result["candidate_bob"])))

        print(
            "Candidate keys match:",
            np.array_equal(
                result["candidate_alice"],
                result["candidate_bob"]
            )
        )

    else:

        print("\nSTATUS: POSSIBLE EAVESDROPPING DETECTED")

        print("Communication aborted. Do not use this candidate key.")

    print("=" * 45)


# -----------------------------------
# 9. RUN EXPERIMENTS
# -----------------------------------

normal = run_bb84(
    number_of_bits=1024,
    eve_probability=0.0,
    seed=42
)

attack = run_bb84(
    number_of_bits=1024,
    eve_probability=1.0,
    seed=42
)

display_results(normal, "NORMAL COMMUNICATION")

display_results(attack, "COMMUNICATION WITH EVE")


# -----------------------------------
# 10. VISUALIZE QBER
# -----------------------------------

labels = ["Without Eve", "With Eve"]

qber_values = [
    normal["qber"] * 100,
    attack["qber"] * 100
]

plt.figure(figsize=(8, 5))

bars = plt.bar(labels, qber_values)

plt.axhline(
    y=11,
    linestyle="--",
    label="Illustrative 11% threshold"
)

plt.ylabel("Quantum Bit Error Rate (%)")

plt.xlabel("Communication Scenario")

plt.title("Q-Secure: Eavesdropping Detection")

plt.legend()

for bar, value in zip(bars, qber_values):

    plt.text(
        bar.get_x() + bar.get_width() / 2,
        bar.get_height(),
        f"{value:.2f}%",
        ha="center",
        va="bottom"
    )

plt.tight_layout()

plt.show()
