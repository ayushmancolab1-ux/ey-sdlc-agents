# Metadata types, mapping rules and findings

The script reads `sfdx-project.json` (`packageDirectories[].path`, `sourceApiVersion`) and every file under those package directories (`.git`, `node_modules`, `.sfdx`, `.sf` and `.gitignore`d files are skipped). It never calls `sf` and never contacts an org.

## How a file becomes a component
| Source-format location | Metadata type | package.xml member |
|---|---|---|
| `lwc/<bundle>/…` (any file in the bundle folder) | LightningComponentBundle | `<bundle>` |
| `aura/<bundle>/…` | AuraDefinitionBundle | `<bundle>` |
| `staticresources/<name>.*` or `staticresources/<name>/…` | StaticResource | `<name>` |
| `objects/<Object>/fields/<Field>.field-meta.xml` (and other child types below) | CustomField … | `<Object>.<Field>` |
| `email/<Folder>/<Name>.email` + `-meta.xml` | EmailTemplate | `<Folder>/<Name>` |
| `<anything>/<Name>.<suffix>-meta.xml` | from the suffix table | `<Name>` |
| `<Name>.cls`, `.trigger`, `.page`, `.component`, `.email` (code next to its meta) | from the suffix table | `<Name>` |

Other files (READMEs, Jest config, images outside a static resource) are ignored. A `-meta.xml` file with an unknown suffix is listed in `artifacts.unrecognised` and left out of package.xml.

### Suffix table
| Suffix | Type | Suffix | Type |
|---|---|---|---|
| `cls` | ApexClass | `trigger` | ApexTrigger |
| `page` | ApexPage | `component` | ApexComponent |
| `object` | CustomObject | `field` | CustomField (child) |
| `listView` | ListView (child) | `recordType` | RecordType (child) |
| `validationRule` | ValidationRule (child) | `webLink` | WebLink (child) |
| `compactLayout` | CompactLayout (child) | `fieldSet` | FieldSet (child) |
| `businessProcess` | BusinessProcess (child) | `flow` | Flow |
| `layout` | Layout | `permissionset` | PermissionSet |
| `permissionsetgroup` | PermissionSetGroup | `profile` | Profile |
| `resource` | StaticResource | `tab` | CustomTab |
| `app` | CustomApplication | `labels` | CustomLabels |
| `md` | CustomMetadata | `flexipage` | FlexiPage |
| `quickAction` | QuickAction | `globalValueSet` | GlobalValueSet |
| `standardValueSet` | StandardValueSet | `namedCredential` | NamedCredential |
| `remoteSite` | RemoteSiteSetting | `cspTrustedSite` | CspTrustedSite |
| `customPermission` | CustomPermission | `messageChannel` | LightningMessageChannel |
| `email` | EmailTemplate | `workflow` | Workflow |
| `sharingRules` | SharingRules | `assignmentRules` | AssignmentRules |
| `approvalProcess` | ApprovalProcess | `connectedApp` | ConnectedApp |
| `duplicateRule` | DuplicateRule | `matchingRule` | MatchingRules |
| `settings` | Settings | `group` | Group |
| `queue` | Queue | `role` | Role |

"Child" types live under `objects/<Object>/<folder>/` and their member is `<Object>.<Name>`. Folder-based types other than email (reports, dashboards, documents) are not mapped yet; they appear in `artifacts.unrecognised`.

## Relationships
- **Apex class → tests** (`artifacts.apex_tests`): a test class is any class whose declaration carries `@isTest`. A class maps to the tests named `<C>Test`, `<C>_Test`, `<C>Tests`, `Test<C>` or `Test_<C>`, plus any test class whose code (comments removed) mentions `<C>` as a whole word. Interfaces and enums are not expected to have tests.
- **Trigger → handlers** (`artifacts.triggers`): the trigger's object and events from its header, and every project Apex class it references.
- **LWC dependencies** (`artifacts.lwc`): `import … from 'c/x'`, dynamic `import('c/x')` and `<c-x-y>` tags in templates (`c-x-y` → `xY`). `missing` lists dependencies that are not bundles in this project (they may come from a managed or unlocked package dependency).
- **Objects** (`artifacts.objects`): each object folder with its custom fields; `custom` is true for `__c` objects.

## Findings
| Rule | Finding | Severity |
|---|---|---|
| EY-SFINV-001 | Component API version is older than the project API version | low |
| EY-SFINV-002 | Component API version is newer than the project API version | medium |
| EY-SFINV-003 | Apex class has no test class | low |
| EY-SFINV-004 | LWC imports a c/ component that is not in the project | medium |
| EY-SFINV-005 | Trigger has no handler class (logic in the trigger body) | low |
| EY-SFINV-006 | Metadata XML could not be parsed | medium |

The project API version is `--api-version` when given, else `sourceApiVersion`. Only `-meta.xml` files that contain `<apiVersion>` are compared (classes, triggers, LWC, Aura, pages, flows, email templates…).

## package.xml generation
`--generate-manifest OUT.xml` writes:

```xml
<?xml version="1.0" encoding="UTF-8"?>
<Package xmlns="http://soap.sforce.com/2006/04/metadata">
    <types>
        <members>AccountService</members>
        <name>ApexClass</name>
    </types>
    <version>62.0</version>
</Package>
```

Types are sorted by name and members are sorted within each type. `<version>` is `--api-version`, else `sourceApiVersion`, else `62.0`. Without `--changed-since` every component is included.

## Changed components (`--changed-since REF`)
- Changed files are `git diff --name-status --relative --no-renames REF` (committed and uncommitted changes against REF) plus untracked files that are not ignored.
- A component is selected when any of its files changed: editing `accountList.html` selects the whole `accountList` bundle, and editing only `X.cls-meta.xml` selects `ApexClass X`.
- Deleted files go to `artifacts.changed.deleted`. They are not added to package.xml; deleting metadata from an org needs a separate `destructiveChanges.xml`, which a human should review.
- Git is required only for this flag (exit 3 if git is missing, exit 2 if REF does not exist or `--path` is not in a repository).
