# Incident communication templates

Facts only: impact, what is being done, next update time. No speculation about cause, no blame, no customer names or personal data. Times in UTC with the local time in brackets if the audience needs it.

## Internal: incident declared
> **[SEV<n>] <service>: <one-line impact>**
> Started: <time UTC>. Detected by: <alert / report>.
> Impact: <who and what is affected>. Not affected: <what still works>.
> Incident commander: <role or handle>. Channel: <channel>.
> Current action: <investigating / mitigating with …>.
> Next update: <time UTC>.

## Internal: update
> **[SEV<n>] <service> update <n>**
> Status: investigating / mitigating / monitoring / resolved.
> Since last update: <actions and results>.
> Current hypothesis: <short, labelled as hypothesis>.
> Next step: <action, owner role>. Next update: <time UTC>.

## External: status page
**Investigating**: We are investigating reports of <user-visible problem> affecting <feature>. We will update by <time>.

**Identified**: We have identified the cause of <problem> and are applying a fix. Some users may still see <symptom>. Next update by <time>.

**Monitoring**: A fix has been applied and <feature> is recovering. We are monitoring to confirm.

**Resolved**: <Feature> has been working normally since <time>. We apologise for the disruption. A review is under way.

## Internal: resolved and handoff
> **[SEV<n>] <service>: resolved at <time UTC>**
> Duration: <start> to <end>. Mitigation: <action>.
> Recovery confirmed by: <metric held for n minutes>.
> Follow-ups: root-cause fix -> <ticket> (ey-defect-resolution); post-incident review -> <date> (ey-post-incident-review).
