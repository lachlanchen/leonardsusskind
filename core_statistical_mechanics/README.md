# Introduction

This folder preserves an older statistical mechanics PDF note set based on Leonard Susskind's lectures.

Provenance note:

- the lesson PDFs align with the La Passerelle statistical mechanics notes at <https://www.lapasserelle.com/statistical_mechanics/>
- the public source page labels `Notetaker` and links that attribution to the `André Cabannes webmaster` page
- the fuller provenance note is recorded in [`../references/lapasserelle_susskind_pdf_provenance.md`](../references/lapasserelle_susskind_pdf_provenance.md)

## A one-bit puzzle for the 2013 lectures

Two friends share eight dumplings. They flip a fair coin independently for each one. Heads gives it to you, tails to me. All you remember is that **one of us got five and the other got three**.

You can read one line of the receipt. Which would you choose?

1. Who got the first dumpling?
2. Who got five dumplings?

Which answer rules out more possible sequences of flips? Which helps more if you only want to know who got five?

<details>
<summary>Count the sequences that survive each clue</summary>

There are 56 ways to choose the five places for heads, and 56 ways to choose three. These 112 sequences are equally likely given the split.

Suppose you got the first dumpling. In the seven remaining places, you need four more heads to finish with five, or two more to finish with three.

| What you know | You got five | I got five | Total |
|---|---:|---:|---:|
| You got the first | 35 | 21 | 56 |
| You got five | 56 | 0 | 56 |

Each row is a separate answer you might read. If my name is on the receipt instead, swap the two middle columns.

Either clue halves the number of possible sequences, giving exactly one bit about the sequence. But the person who got the first dumpling has only a 35/56 chance of getting five. That’s 5/8. The second clue settles that question completely.

</details>

[Move the dumplings and see all 256 sequences](https://lazying.art/yum-cha/eight.html) · [廣東話](https://lazying.art/yum-cha/eight-zh.html) · [简体中文](https://lazying.art/yum-cha/eight-hans.html)

Compare this with the one-tail example in [Stanford’s Lecture 1 at 1:40:25](https://www.youtube.com/watch?v=D1RzvXDXyqA&t=6025s) and the section “Coins, Bits, and Explicit Counting” in our [2013 lecture notes](../generated_course_notes/core/statistical_mechanics/2013_spring_theoretical_minimum/chapters/lecture_01/lecture.pdf). The exercise is an independent community contribution.
