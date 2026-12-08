# Refactoring catalogue

Each entry: the smell that calls for it, the mechanical steps, and the trap to avoid. Apply one at a time and run the covering tests after each. Names follow the common refactoring vocabulary so plans and commit messages are easy to read.

## Characterisation tests (do this first when coverage is missing)
- **Smell:** code with no tests that you need to change.
- **Steps:** call the unit with representative inputs, record what it actually returns or does (including odd results and exceptions), and assert exactly that. Cover each branch you will touch. Name tests `characterises_<behaviour>` so nobody mistakes them for a specification.
- **Trap:** "fixing" a strange result while writing the test. Pin it as it is; raise the oddity separately.

## Composing methods

### Extract Method / Extract Function
- **Smell:** a long function; a block with a comment explaining what it does; the same few lines in several places.
- **Steps:** pick a block with one purpose → identify the variables it reads (become parameters) and writes (become the return value) → move it to a well-named function → replace the block with a call → run tests.
- **Trap:** a block that writes several locals. Extract a small result object, or split the block first.

### Inline Method / Inline Variable
- **Smell:** a function or temporary whose body is as clear as its name; pointless indirection.
- **Steps:** check it isn't overridden or called reflectively → replace calls with the body → delete it.

### Replace Temp with Query
- **Smell:** a local variable computed once and used in several places, blocking extraction.
- **Steps:** move the expression into a side-effect-free function and call it where the temp was used.
- **Trap:** expensive or non-deterministic expressions (time, random, I/O). Keep the temp there.

### Introduce Explaining Variable
- **Smell:** a long boolean or arithmetic expression.
- **Steps:** assign sub-expressions to named constants (`isOverLimit`, `isPreferredCustomer`).

## Simplifying conditionals

### Guard Clauses (Replace Nested Conditional with Guard Clauses)
- **Smell:** arrow-shaped code, with the happy path buried four levels deep.
- **Steps:** handle each exceptional case first with an early return or throw → un-nest the main path.
- **Trap:** code after the nested block that still has to run (cleanup, logging). Use `finally` or keep it explicit.

### Decompose Conditional
- **Smell:** a complicated `if` condition and branches doing several things.
- **Steps:** extract the condition into a predicate function and each branch into its own function.

### Consolidate Conditional / Duplicate Fragments
- **Smell:** several conditions giving the same result; identical code at the start or end of every branch.
- **Steps:** combine the conditions with `||` into one predicate; move shared fragments outside the conditional.

### Replace Conditional with Polymorphism / Strategy / Lookup Table
- **Smell:** a `switch` or `if`-chain on a type code repeated in several places.
- **Steps:** create an interface with one implementation per case (or a map from key to handler) → move each branch's body → replace the switch with dispatch.
- **Trap:** over-engineering a single, stable switch. Do this only when the switch is duplicated or grows every release.

### Introduce Null Object / Optional
- **Smell:** repeated `if (x != null)` checks for the same "absent" case.
- **Steps:** create a neutral implementation, or return `Optional`/`undefined`-safe types at the boundary.

## Moving features between objects

### Extract Class
- **Smell:** a class with several responsibilities (a God class); groups of fields and methods used together.
- **Steps:** create the new class → move fields first, then methods that use only them → have the old class delegate → update callers if the delegation is no longer needed.

### Move Method / Move Field
- **Smell:** feature envy: a method that uses another class's data more than its own.
- **Steps:** copy to the target → make the original delegate → run tests → update callers → delete the original.

### Introduce Parameter Object
- **Smell:** the same three or more parameters travelling together (data clump); long parameter lists.
- **Steps:** create an immutable value type → add an overload taking it → migrate callers → remove the old signature (only if it isn't public API).

### Hide Delegate / Remove Middle Man
- **Smell:** call chains like `a.getB().getC().doX()` (Law of Demeter), or a class that only forwards.
- **Steps:** add a method on `a` that does the chain, or let callers talk to the delegate directly.

## Removing duplication

### Extract shared helper / Pull Up Method
- **Smell:** the same logic in two or more places (sibling classes, controllers, components).
- **Steps:** make the copies identical first (small renames) → extract one shared function or base-class method → replace each copy → run tests after each replacement.
- **Trap:** "duplicates" that only look alike but change for different reasons. Merging them couples two features. Rule of three: wait for the third copy if unsure.

### Form Template Method
- **Smell:** subclasses with the same algorithm shape but different steps.
- **Steps:** pull the shared skeleton up, leave the varying steps abstract or as hooks.

## Applying SOLID (as smells, not rules)

| Principle | Smell | Typical refactoring |
|---|---|---|
| Single responsibility | Class changes for unrelated reasons; name contains "And", "Manager", "Util" | Extract Class |
| Open/closed | Every new variant edits the same switch | Replace Conditional with Polymorphism |
| Liskov substitution | Subclass throws "not supported" or checks its own type | Replace Inheritance with Delegation |
| Interface segregation | Implementers stub out half the interface | Split the interface by client |
| Dependency inversion | Business logic `new`s up its database or HTTP client | Introduce an interface at the boundary and inject it |

## Dead code
- **Smell:** unused functions, classes, exports, parameters, feature flags that are always on, commented-out code.
- **Steps:** confirm "unused" by searching for the name as a string as well (reflection, DI config, routes, templates, Salesforce metadata such as flows, Visualforce, Lightning pages, permission sets) → delete → build and run tests.
- **Trap:** public library APIs and entry points discovered by convention (Spring beans, Next.js routes, Angular lazy modules, `@AuraEnabled` and `@InvocableMethod` Apex). Mark these as low confidence and ask.

## Stack notes
- **Java / Spring:** IDE refactorings are safe for renames and extracts; watch for Spring proxies (self-invocation bypasses `@Transactional` after Extract Method within the same bean).
- **TypeScript / React:** extracting a component changes React's reconciliation identity if you define it inside another component; define it at module level. Extracting hooks: keep hook call order unconditional.
- **Python:** keep public names importable (re-export from the old module) when moving functions.
- **Apex:** refactors that split a trigger's logic must keep bulk behaviour; move logic into a handler class, never into per-record methods that run SOQL or DML. Re-run the class's test class and check coverage stays at or above 75%.
- **C# / .NET:** watch `partial` classes and source generators when moving members.

## Commit hygiene
One refactoring per commit where practical, with a message naming it, for example `refactor(orders): extract method validateLimits from place()`. Never mix refactoring and behaviour change in one commit.
