"""Regression tests for JavaScript input provenance."""

import unittest

from cbput.analyzers.javascript import (
    mapped_aria_input_indices,
)


def loop(source="data"):
    return (
        "for(const [id,label] of Object.entries("
        + source +
        ")){"
        "const button=document.getElementById(id);"
        "button.setAttribute('aria-label',label);"
        "}"
    )


def handler(body, parameters="enabled,data"):
    return f"({parameters})=>{{{body}}}"


class ProvenanceTests(unittest.TestCase):

    def check(self, body, expected, parameters="enabled,data"):
        self.assertEqual(
            mapped_aria_input_indices(
                handler(body, parameters)
            ),
            expected,
        )

    def test_first_parameter(self):
        self.check(loop("enabled"), {0})

    def test_second_parameter(self):
        self.check(loop(), {1})

    def test_immutable_alias(self):
        self.check(
            "const labels=data;" + loop("labels"),
            {1},
        )

    def test_alias_chain(self):
        self.check(
            "const a=data;const b=a;" + loop("b"),
            {1},
        )

    def test_unrelated_dictionary(self):
        self.check(
            "const labels={play:'Play'};" + loop("labels"),
            set(),
        )

    def test_reassigned_parameter(self):
        self.check("data={};" + loop(), set())

    def test_mutable_alias(self):
        self.check(
            "let labels=data;" + loop("labels"),
            set(),
        )

    def test_empty_fallback(self):
        self.check(
            "const labels=data||{};" + loop("labels"),
            {1},
        )

    def test_unrelated_fallback(self):
        self.check(
            "const labels=data||enabled;" + loop("labels"),
            set(),
        )

    def test_state_property(self):
        self.check(
            "window.state={labels:data||{}};"
            "const labels=window.state?.labels||{};"
            + loop("labels"),
            {1},
        )

    def test_wrong_state_property(self):
        self.check(
            "window.state={labels:data};"
            "const labels=window.state.other;"
            + loop("labels"),
            set(),
        )

    def test_state_replacement(self):
        self.check(
            "window.state={labels:data};"
            "window.state={labels:{}};"
            + loop("window.state.labels"),
            set(),
        )

    def test_invoked_function(self):
        self.check(
            "const apply=()=>{" + loop() + "};apply();",
            {1},
        )

    def test_uncalled_function(self):
        self.check(
            "const apply=()=>{" + loop() + "};",
            set(),
        )

    def test_shadowed_parameter(self):
        self.check(
            "const apply=()=>{const data={};"
            + loop() + "};apply();",
            set(),
        )

    def test_benchmark_style_state(self):
        self.check(
            "window.state={enabled:!!enabled,data:data||{}};"
            "const apply=()=>{"
            "const labels=window.state?.data||{};"
            + loop("labels") +
            "};window.apply=apply;apply();",
            {1},
        )


if __name__ == "__main__":
    unittest.main()
