"""Simple two-locus hamster genetics: coat colour and pattern.

Each locus has a list of alleles in dominance order (first = most dominant).
A genotype is a two-letter string. The phenotype is the most dominant allele.
"""

import random

import config


def dominance_order(locus):
    return tuple(config.GENETICS[locus]["alleles"])


def normalize(locus, genotype):
    """Sort the two alleles so the most dominant one comes first."""
    order = dominance_order(locus)
    return "".join(sorted(genotype, key=order.index))


def phenotype(locus, genotype):
    """Return the visible trait for `genotype` at `locus`."""
    spec = config.GENETICS[locus]
    order = spec["alleles"]
    dominant = min(genotype, key=order.index)
    return spec["phenotypes"][dominant]


def random_genotype(locus, rng=random):
    """Build a random genotype for shelter hamsters."""
    alleles = dominance_order(locus)
    return normalize(locus, rng.choice(alleles) + rng.choice(alleles))
