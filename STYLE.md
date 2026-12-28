# Writing rules (STE)

Write all documents in this repository in ASD-STE100 Simplified Technical English (STE). STE is a controlled language for technical documents. It has a set of writing rules and a dictionary of approved words. Text in STE is clear and short, and readers who do not speak English as a first language can read it easily.

## Where to use STE

Use STE for:

- Markdown files, for example `README.md`, `SECURITY.md` and the files in `docs/`
- HTML pages, and the text that a site or an app shows
- Text that a program writes into a page or a report

Do not use STE for:

- License text, legal notices and the "not affiliated" notice. Keep their words as they are.
- Text that you quote from a source. Show the quote as a quote.
- Code, commands, file names, field names and values
- Labels on a screen. Write each label exactly as the screen shows it, in **bold**.
- Names of products, organizations, laws and data sets

## The standard

The current standard is ASD-STE100 Issue 9 (January 2025). You can get a free copy from the [ASD-STE100 website](https://www.asd-ste100.org/). If this file and the standard are different, the standard is correct. Do not put a copy of the standard or its dictionary in a public repository.

## The rules in short form

### Words

- Use only the approved words in the STE dictionary. Use each word only with its approved meaning and as its approved part of speech.
- You can also use technical names and technical verbs from the subject field. Examples of technical names are "repository", "workflow" and "API key". Examples of technical verbs are "commit", "deploy" and "scan".
- Use one word for one thing, and use the same word each time. For example, do not write "folder" in one sentence and "directory" in the next sentence.
- Use American English spelling.

### Noun clusters

- Do not put more than three nouns together. For example, do not write `data load job failure message`. Write "the message that shows when the data load fails".

### Verbs

- Use only these verb forms: the infinitive, the imperative, the simple present, the simple past, the simple future, and the past participle as an adjective.
- Do not use a verb form that ends in "-ing", except in a technical name. Write "before you deploy the site" and not `before deploying the site`.
- Use the active voice. Write "the workflow scans the site" and not `the site is scanned by the workflow`. In descriptive text, you can use the passive voice only when you do not know who or what does the action.
- Use a verb to show an action. Write "test the site" and not `do a test of the site`.
- Do not use phrasal verbs. Write "install" and not `set up`. Write "start" and not `start up`.

### Sentences and paragraphs

- Write short sentences. A sentence in a procedure has a maximum of 20 words. A sentence in descriptive text has a maximum of 25 words.
- Do not remove words to make a sentence shorter. Keep words such as "the", "a" and "that" where they make the meaning clear.
- Do not use contractions. Write "do not" and not `don't`.
- Use a vertical list for complex text.
- Use connecting words, for example "but", "then" and "because", to show how two sentences are related.
- Give a paragraph only one topic, and put the topic in the first sentence. A paragraph has a maximum of six sentences.

### Procedures

- Write each step as a command. Start the step with a verb, for example "Open", "Select" or "Run".
- Write one instruction in each sentence. Put two actions in one sentence only when the reader does them at the same time.
- If a step has a condition, write the condition first. Write "If the check fails, read the log" and not `Read the log if the check fails`.
- Use a note only to give information. Do not put an instruction in a note.

### Warnings and cautions

- Use WARNING for a risk to persons. Use CAUTION for a risk to equipment, data or security.
- Start a warning or a caution with a clear command. Then give the risk.

For example:

> **CAUTION:** Do not put an API key in a file in this repository. The repository is public, and each person who can see a key can use it.

### Punctuation and word count

- Do not use semicolons. Write two sentences.
- You can use parentheses.
- Use a hyphen to join words that have one meaning together, for example "read-only".
- A word with a hyphen counts as one word.

## House words

Use the words in the right column.

| Do not write | Write |
| --- | --- |
| `utilize` | use |
| `ensure` | make sure |
| `in order to` | to |
| `prior to` | before |
| `via` | through, with or by |
| `e.g.` | for example |
| `i.e.` | that is |
| `etc.` | Give the full list. |
| `and/or` | Write the two cases. |
| `please` | Delete it. |
| `will be able to` | can |
| `set up` | make, or install |
| `turn on`, `turn off` | start, stop, or select the label on the screen |
| `log in`, `sign in` | Write the label on the screen, for example "select **Sign in**". |
| `the following` | these, or "the steps that follow" |

## Technical names in a repository

Write the technical names of your showcase in `.ste.toml`. The check then accepts these names as they are. For example, "secret scanning" is the name of a GitHub feature, so the "-ing" check does not look at it.

## The STE check

The STE check (`.github/actions/ste-check/`) reads Markdown and HTML files. It finds the errors that a program can measure.

| Code | Level | What the check finds |
| --- | --- | --- |
| `STE-LEN` | Error | A sentence that has too many words |
| `STE-SEMI` | Error | A semicolon |
| `STE-CONTR` | Error | A contraction |
| `STE-LATIN` | Error | A Latin abbreviation |
| `STE-PARA` | Warning | A paragraph that has more than six sentences |
| `STE-ING` | Warning | A word that ends in "-ing" and is not in a technical name |
| `STE-PASSIVE` | Warning | A passive verb with "by", and each passive verb in a procedure step |
| `STE-PHRASAL` | Warning | A phrasal verb |
| `STE-WORD` | Warning | A word from the left column of the house words |

An error stops the check. A warning shows in the log, but it does not stop the check. Examine each warning. Some warnings are not errors, for example a past participle that is an adjective.

The check counts code, a web address and a number as one word. It does not read code blocks, text in bold, or text between backticks. To show a word that is not correct, put it between backticks, as this file does.

To run the check on your computer, go to the root of the repository and run this command:

```
python .github/actions/ste-check/ste_check.py .
```

The check also runs at these times:

- Each commit, if you installed the commit checks with `pre-commit install`
- Each push and each pull request, in the **Docs style** workflow

The check cannot find all errors. It does not know which words are approved, and it cannot find noun clusters. Before you publish a document, read it again with the STE dictionary.

## Examples

| Not STE | STE |
| --- | --- |
| `Keys are stored in the data environment and are only exposed to the load job.` | The `data` environment holds the keys. Only the load job can read them. |
| `Before deploying, make sure the build passes.` | Before you deploy the site, make sure that the build is successful. |
| `If you don't have a key, the workflow won't be able to load data.` | If you do not have a key, the workflow cannot load the data. |
| `Set up the commit checks, i.e. run pre-commit install.` | Install the commit checks. To do this, run `pre-commit install`. |
