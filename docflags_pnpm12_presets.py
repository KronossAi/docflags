"""pnpm 12.30.1 native parser help and pinned source overrides."""

_COMMON = 'aggregate-output allow-unused-patches auto-dedupe cache-dir= changed-files-ignore-pattern= child-concurrency= color dangerously-allow-all-builds dir= engine-strict env-file= fail-if-no-match filter-prod= filter= force-legacy-deploy frozen-lockfile frozen-store global-dir= help hoist hoist-pattern= http-proxy= https-proxy= ignore-pnpmfile ignore-scripts ignore-workspace include-workspace-root link-workspace-packages local-address= lockfile lockfile-dir= lockfile-include-tarball-url lockfile-only loglevel= merge-git-branch-lockfiles merge-git-branch-lockfiles-branch-pattern= minimum-release-age-exclude= minimum-release-age= modules-dir= no-allow-unused-patches no-auto-dedupe no-dangerously-allow-all-builds no-engine-strict no-fail-if-no-match no-force-legacy-deploy no-frozen-lockfile no-frozen-store no-hoist no-include-workspace-root no-link-workspace-packages no-lockfile no-lockfile-include-tarball-url no-node-experimental-package-map no-offline no-optimistic-repeat-install no-prefer-frozen-lockfile no-prefer-offline no-prefer-workspace-packages no-progress no-proxy= no-save-workspace-protocol no-shamefully-hoist no-shared-workspace-lockfile no-side-effects-cache no-side-effects-cache-readonly no-sort no-strict-peer-dependencies no-strict-ssl no-trust-lockfile no-unsafe-perm no-verify-store-integrity no-virtual-store-only node-experimental-package-map node-linker= npmrc-auth-file= offline optimistic-repeat-install package-import-method= parallel pm-on-fail= prefer-frozen-lockfile prefer-offline prefer-workspace-packages public-hoist-pattern= recursive registry= reporter= reverse runtime-on-fail= save-workspace-protocol shamefully-hoist shared-workspace-lockfile side-effects-cache side-effects-cache-readonly silent sort state-dir= store-dir= stream strict-peer-dependencies strict-ssl test-pattern= trust-lockfile trust-policy-exclude= trust-policy-ignore-after= trust-policy= unsafe-perm use-stderr verify-store-integrity virtual-store-dir= virtual-store-only workspace-concurrency= workspace-packages= workspace-root yes'
_ALIASES = {'--userconfig': '--npmrc-auth-file', '-C': '--dir', '-F': '--filter', '-h': '--help', '-r': '--recursive', '-w': '--workspace-root', '-y': '--yes'}
_COMMAND_GROUPS = [(['pnpm add'],
  '-s allow-build= config cpu= dev force global ignore-workspace-root-check libc= no-ignore-scripts no-merge-git-branch-lockfiles '
  'no-optional no-save-peer no-save-types optional os= prod save-build save-catalog save-catalog-name= save-dev save-exact save-optional '
  'save-peer save-prefix= save-prod save-tool save-types tilde workspace'),
 (['pnpm install', 'pnpm i'],
  '-s allow-build= config cpu= dev dry-run fetch-min-speed-ki-bps= fetch-timeout= fetch-warn-timeout-ms= fix-lockfile force global '
  'ignore-manifest-check ignore-workspace-root-check libc= network-concurrency= no-ignore-scripts no-merge-git-branch-lockfiles '
  'no-optional no-runtime no-save-peer no-save-types optional os= pnpr-server= prod save-build save-catalog save-catalog-name= save-dev '
  'save-exact save-optional save-peer save-prefix= save-prod save-tool save-types tilde update-checksums user-agent= workspace'),
 (['pnpm install-test', 'pnpm ci', 'pnpm it', 'pnpm clean-install', 'pnpm ic', 'pnpm install-clean'],
  '-s allow-build= cpu= dev dry-run fetch-min-speed-ki-bps= fetch-timeout= fetch-warn-timeout-ms= fix-lockfile force ignore-manifest-check '
  'libc= network-concurrency= no-ignore-scripts no-optional no-runtime optional os= pnpr-server= prod update-checksums user-agent='),
 (['pnpm update', 'pnpm up', 'pnpm upgrade'],
  '-s changeset cpu= depth= dev global include-github-actions interactive latest libc= long no-changeset no-ignore-scripts '
  'no-merge-git-branch-lockfiles no-optional no-save optional os= patches peer pnpr-server= prod save-exact tag= workspace'),
 (['pnpm outdated'],
  '-s compatible dev format= global include-github-actions json long no-ignore-pnpmfile no-ignore-scripts no-lockfile-only '
  'no-merge-git-branch-lockfiles no-optional no-table notes optional prod sort-by='),
 (['pnpm audit'],
  '-s audit-level= dev fix= ignore-registry-errors ignore-unfixable ignore= interactive json no-add-release-age-exclusions '
  'no-ignore-pnpmfile no-ignore-scripts no-lockfile-only no-merge-git-branch-lockfiles no-optional optional prod'),
 (['pnpm change'], '-s bump= no-ignore-pnpmfile no-ignore-scripts no-lockfile-only no-merge-git-branch-lockfiles summary='),
 (['pnpm version'],
  '-s allow-same-version dry-run json message= no-commit-hooks no-git-checks no-git-tag-version no-ignore-pnpmfile no-ignore-scripts '
  'no-lockfile-only no-merge-git-branch-lockfiles preid= release-notes= sign-git-tag tag-version-prefix='),
 (['pnpm lane',
   'pnpm whoami',
   'pnpm star',
   'pnpm unstar',
   'pnpm stars',
   'pnpm ping',
   'pnpm patch-remove',
   'pnpm set-script',
   'pnpm cat-file',
   'pnpm cat-index',
   'pnpm ignored-builds',
   'pnpm store status',
   'pnpm store add',
   'pnpm store prune',
   'pnpm store path',
   'pnpm cache list',
   'pnpm cache list-registries',
   'pnpm cache path',
   'pnpm cache view',
   'pnpm cache delete',
   'pnpm catalog migrate',
   'pnpm ss'],
  '-s no-ignore-pnpmfile no-ignore-scripts no-lockfile-only no-merge-git-branch-lockfiles'),
 (['pnpm list', 'pnpm ll', 'pnpm ls', 'pnpm la'],
  '-s depth= dev exclude-peers find-by= global json long no-ignore-pnpmfile no-ignore-scripts no-merge-git-branch-lockfiles no-optional '
  'only-projects optional parseable prod'),
 (['pnpm licenses', 'pnpm licences'],
  '-s dev json long no-ignore-pnpmfile no-ignore-scripts no-lockfile-only no-merge-git-branch-lockfiles no-optional optional prod'),
 (['pnpm fund'], '-s json no-ignore-pnpmfile no-ignore-scripts no-lockfile-only no-merge-git-branch-lockfiles which='),
 (['pnpm why'],
  '-s depth= dev exclude-peers find-by= global json long no-ignore-pnpmfile no-ignore-scripts no-lockfile-only '
  'no-merge-git-branch-lockfiles no-optional optional parseable prod ranges'),
 (['pnpm view', 'pnpm pkg get', 'pnpm pkg set', 'pnpm pkg delete', 'pnpm pkg fix', 'pnpm info', 'pnpm show', 'pnpm v'],
  '-s json no-ignore-pnpmfile no-ignore-scripts no-lockfile-only no-merge-git-branch-lockfiles'),
 (['pnpm sbom'],
  '-s dev exclude-peers no-ignore-pnpmfile no-ignore-scripts no-merge-git-branch-lockfiles no-optional optional out= prod sbom-authors= '
  'sbom-format= sbom-spec-version= sbom-supplier= sbom-type= split'),
 (['pnpm deprecate', 'pnpm undeprecate'], '-s no-ignore-pnpmfile no-ignore-scripts no-lockfile-only no-merge-git-branch-lockfiles otp='),
 (['pnpm unpublish'], '-s force no-ignore-pnpmfile no-ignore-scripts no-lockfile-only no-merge-git-branch-lockfiles otp='),
 (['pnpm search', 'pnpm s', 'pnpm se', 'pnpm find'],
  '-s json no-ignore-pnpmfile no-ignore-scripts no-lockfile-only no-merge-git-branch-lockfiles search-limit='),
 (['pnpm pack'],
  '-s dry-run json no-ignore-pnpmfile no-ignore-scripts no-lockfile-only no-merge-git-branch-lockfiles out= pack-destination= '
  'pack-gzip-level= skip-manifest-obfuscation'),
 (['pnpm publish'],
  '-s access= batch dry-run embed-readme force json new-version= no-git-checks no-ignore-pnpmfile no-lockfile-only '
  'no-merge-git-branch-lockfiles no-release-notes otp= provenance publication-name= publish-branch= publish-wait-timeout= release-notes= '
  'report-summary skip-manifest-obfuscation tag='),
 (['pnpm remove', 'pnpm uninstall', 'pnpm rm', 'pnpm un', 'pnpm uni'],
  '-s global no-ignore-pnpmfile no-ignore-scripts no-merge-git-branch-lockfiles save-dev save-optional save-prod'),
 (['pnpm patch'], '-s edit-dir= ignore-existing no-ignore-pnpmfile no-ignore-scripts no-lockfile-only no-merge-git-branch-lockfiles'),
 (['pnpm patch-commit'], '-s no-ignore-pnpmfile no-ignore-scripts no-lockfile-only no-merge-git-branch-lockfiles patches-dir='),
 (['pnpm peers'], '-s global json no-ignore-pnpmfile no-ignore-scripts no-merge-git-branch-lockfiles'),
 (['pnpm run', 'pnpm run-script'],
  'dry-run if-present json no-ignore-pnpmfile no-ignore-scripts no-lockfile-only no-merge-git-branch-lockfiles sequential'),
 (['pnpm exec'], '-s no-ignore-pnpmfile no-ignore-scripts no-lockfile-only no-merge-git-branch-lockfiles shell-mode'),
 (['pnpm dlx'],
  '-s allow-build= cpu= libc= no-ignore-pnpmfile no-ignore-scripts no-lockfile-only no-merge-git-branch-lockfiles os= package= shell-mode '
  'version'),
 (['pnpm create'],
  '-s allow-build= cpu= libc= no-ignore-pnpmfile no-ignore-scripts no-lockfile-only no-merge-git-branch-lockfiles os= shell-mode'),
 (['pnpm bin', 'pnpm root', 'pnpm prefix'],
  '-s global no-ignore-pnpmfile no-ignore-scripts no-lockfile-only no-merge-git-branch-lockfiles'),
 (['pnpm get',
   'pnpm set',
   'pnpm config set',
   'pnpm config get',
   'pnpm config delete',
   'pnpm config list',
   'pnpm c set',
   'pnpm c get',
   'pnpm c delete',
   'pnpm c list'],
  '-s global json location= no-ignore-pnpmfile no-ignore-scripts no-lockfile-only no-merge-git-branch-lockfiles'),
 (['pnpm pack-app'],
  '-s entry= no-ignore-pnpmfile no-ignore-scripts no-lockfile-only no-merge-git-branch-lockfiles output-dir= output-name= runtime= '
  'target='),
 (['pnpm approve-builds'], '-s all global no-ignore-pnpmfile no-ignore-scripts no-lockfile-only no-merge-git-branch-lockfiles'),
 (['pnpm approve', 'pnpm permissions approve'],
  '-s all capability= global no-ignore-pnpmfile no-ignore-scripts no-lockfile-only no-merge-git-branch-lockfiles'),
 (['pnpm link', 'pnpm ln'], '-s hard no-ignore-pnpmfile no-ignore-scripts no-lockfile-only no-merge-git-branch-lockfiles'),
 (['pnpm import'], '-s no-ignore-pnpmfile no-ignore-scripts no-lockfile-only no-merge-git-branch-lockfiles pnpr-server='),
 (['pnpm dedupe'], '-s check no-ignore-scripts no-merge-git-branch-lockfiles no-runtime'),
 (['pnpm deploy'],
  '-s allow-build= cpu= dev dry-run fetch-min-speed-ki-bps= fetch-timeout= fetch-warn-timeout-ms= fix-lockfile force ignore-manifest-check '
  'legacy libc= network-concurrency= no-ignore-scripts no-optional no-runtime optional os= pnpr-server= prod update-checksums user-agent='),
 (['pnpm prune'], '-s dev no-ignore-pnpmfile no-ignore-scripts no-lockfile-only no-merge-git-branch-lockfiles no-optional optional prod'),
 (['pnpm fetch'], '-s dev no-ignore-scripts no-lockfile-only no-merge-git-branch-lockfiles prod'),
 (['pnpm unlink', 'pnpm dislink'], '-s no-ignore-scripts no-lockfile-only no-merge-git-branch-lockfiles'),
 (['pnpm cache prune'], '-s dry-run no-ignore-pnpmfile no-ignore-scripts no-lockfile-only no-merge-git-branch-lockfiles'),
 (['pnpm permissions list'], '-s capability= no-ignore-pnpmfile no-ignore-scripts no-lockfile-only no-merge-git-branch-lockfiles status=')]
_ALIAS_GROUPS = [(['pnpm add'],
  {'--production': '--prod',
   '-D': '--save-dev',
   '-E': '--save-exact',
   '-O': '--save-optional',
   '-P': '--save-prod',
   '-d': '--save-dev',
   '-e': '--save-exact',
   '-g': '--global',
   '-o': '--save-optional',
   '-p': '--save-prod'}),
 (['pnpm install', 'pnpm i'],
  {'--production': '--prod',
   '-D': '--dev',
   '-E': '--save-exact',
   '-O': '--save-optional',
   '-P': '--prod',
   '-d': '--save-dev',
   '-e': '--save-exact',
   '-g': '--global',
   '-o': '--save-optional',
   '-p': '--save-prod'}),
 (['pnpm install-test',
   'pnpm sbom',
   'pnpm ci',
   'pnpm deploy',
   'pnpm prune',
   'pnpm fetch',
   'pnpm it',
   'pnpm clean-install',
   'pnpm ic',
   'pnpm install-clean'],
  {'--production': '--prod', '-D': '--dev', '-P': '--prod'}),
 (['pnpm update', 'pnpm up', 'pnpm upgrade'],
  {'--production': '--prod',
   '-D': '--dev',
   '-E': '--save-exact',
   '-L': '--latest',
   '-P': '--prod',
   '-g': '--global',
   '-i': '--interactive'}),
 (['pnpm outdated', 'pnpm list', 'pnpm ll', 'pnpm why', 'pnpm ls', 'pnpm la'],
  {'--production': '--prod', '-D': '--dev', '-P': '--prod', '-g': '--global'}),
 (['pnpm audit'], {'--production': '--prod', '-D': '--dev', '-P': '--prod', '-i': '--interactive'}),
 (['pnpm change',
   'pnpm lane',
   'pnpm fund',
   'pnpm view',
   'pnpm whoami',
   'pnpm deprecate',
   'pnpm undeprecate',
   'pnpm unpublish',
   'pnpm star',
   'pnpm unstar',
   'pnpm stars',
   'pnpm ping',
   'pnpm search',
   'pnpm pack',
   'pnpm publish',
   'pnpm patch-commit',
   'pnpm patch-remove',
   'pnpm set-script',
   'pnpm cat-file',
   'pnpm cat-index',
   'pnpm ignored-builds',
   'pnpm link',
   'pnpm import',
   'pnpm dedupe',
   'pnpm unlink',
   'pnpm pkg get',
   'pnpm pkg set',
   'pnpm pkg delete',
   'pnpm pkg fix',
   'pnpm store status',
   'pnpm store add',
   'pnpm store prune',
   'pnpm store path',
   'pnpm cache list',
   'pnpm cache list-registries',
   'pnpm cache path',
   'pnpm cache view',
   'pnpm cache delete',
   'pnpm cache prune',
   'pnpm catalog migrate',
   'pnpm permissions list',
   'pnpm info',
   'pnpm show',
   'pnpm v',
   'pnpm s',
   'pnpm se',
   'pnpm find',
   'pnpm ss',
   'pnpm ln',
   'pnpm dislink'],
  {}),
 (['pnpm version'], {'-m': '--message'}),
 (['pnpm licenses', 'pnpm licences'], {'--production': '--prod', '-D': '--dev', '-O': '--optional', '-P': '--prod'}),
 (['pnpm remove', 'pnpm uninstall', 'pnpm rm', 'pnpm un', 'pnpm uni'],
  {'-D': '--save-dev', '-O': '--save-optional', '-P': '--save-prod', '-g': '--global'}),
 (['pnpm patch'], {'-d': '--edit-dir'}),
 (['pnpm peers',
   'pnpm bin',
   'pnpm root',
   'pnpm prefix',
   'pnpm get',
   'pnpm set',
   'pnpm approve-builds',
   'pnpm approve',
   'pnpm config set',
   'pnpm config get',
   'pnpm config delete',
   'pnpm config list',
   'pnpm permissions approve',
   'pnpm c set',
   'pnpm c get',
   'pnpm c delete',
   'pnpm c list'],
  {'-g': '--global'}),
 (['pnpm run', 'pnpm run-script'], {'-s': '--sequential'}),
 (['pnpm exec', 'pnpm create'], {'-c': '--shell-mode'}),
 (['pnpm dlx'], {'-c': '--shell-mode', '-v': '--version'}),
 (['pnpm pack-app'], {'-o': '--output-dir', '-t': '--target'})]
_ROUTE_GROUPS = [(['pnpm add'],
  {'1': '--aggregate-output --allow-unused-patches --cache-dir --changed-files-ignore-pattern --child-concurrency --color '
        '--dangerously-allow-all-builds --dir --engine-strict --env-file --fail-if-no-match --filter --filter-prod --force-legacy-deploy '
        '--frozen-lockfile --frozen-store --global-dir --hoist --hoist-pattern --http-proxy --https-proxy --ignore-workspace '
        '--include-workspace-root --link-workspace-packages --local-address --lockfile --lockfile-include-tarball-url --loglevel '
        '--merge-git-branch-lockfiles --merge-git-branch-lockfiles-branch-pattern --minimum-release-age --minimum-release-age-exclude '
        '--modules-dir --no-allow-unused-patches --no-dangerously-allow-all-builds --no-engine-strict --no-fail-if-no-match '
        '--no-force-legacy-deploy --no-frozen-lockfile --no-frozen-store --no-hoist --no-include-workspace-root '
        '--no-link-workspace-packages --no-lockfile --no-lockfile-include-tarball-url --no-merge-git-branch-lockfiles '
        '--no-node-experimental-package-map --no-offline --no-optimistic-repeat-install --no-prefer-frozen-lockfile --no-prefer-offline '
        '--no-prefer-workspace-packages --no-progress --no-proxy --no-save-workspace-protocol --no-shamefully-hoist '
        '--no-shared-workspace-lockfile --no-side-effects-cache --no-side-effects-cache-readonly --no-sort --no-strict-peer-dependencies '
        '--no-strict-ssl --no-trust-lockfile --no-unsafe-perm --no-verify-store-integrity --no-virtual-store-only '
        '--node-experimental-package-map --node-linker --npmrc-auth-file --offline --optimistic-repeat-install --package-import-method '
        '--parallel --pm-on-fail --prefer-frozen-lockfile --prefer-offline --prefer-workspace-packages --public-hoist-pattern --recursive '
        '--registry --reporter --reverse --runtime-on-fail --save-workspace-protocol --shamefully-hoist --shared-workspace-lockfile '
        '--side-effects-cache --side-effects-cache-readonly --silent --sort --state-dir --store-dir --stream --strict-peer-dependencies '
        '--strict-ssl --test-pattern --trust-lockfile --trust-policy --trust-policy-exclude --trust-policy-ignore-after --unsafe-perm '
        '--use-stderr --userconfig --verify-store-integrity --virtual-store-dir --virtual-store-only --workspace-concurrency '
        '--workspace-packages --workspace-root --yes -C -F -r -s -w -y'}),
 (['pnpm install',
   'pnpm install-test',
   'pnpm ci',
   'pnpm deploy',
   'pnpm i',
   'pnpm it',
   'pnpm clean-install',
   'pnpm ic',
   'pnpm install-clean'],
  {'1': '--aggregate-output --allow-unused-patches --cache-dir --changed-files-ignore-pattern --child-concurrency --color '
        '--dangerously-allow-all-builds --dir --engine-strict --env-file --fail-if-no-match --filter --filter-prod --force-legacy-deploy '
        '--global-dir --hoist --hoist-pattern --http-proxy --https-proxy --ignore-workspace --include-workspace-root '
        '--link-workspace-packages --local-address --lockfile --lockfile-include-tarball-url --loglevel --minimum-release-age '
        '--minimum-release-age-exclude --modules-dir --no-allow-unused-patches --no-dangerously-allow-all-builds --no-engine-strict '
        '--no-fail-if-no-match --no-force-legacy-deploy --no-hoist --no-include-workspace-root --no-link-workspace-packages --no-lockfile '
        '--no-lockfile-include-tarball-url --no-node-experimental-package-map --no-optimistic-repeat-install '
        '--no-prefer-workspace-packages --no-progress --no-proxy --no-save-workspace-protocol --no-shamefully-hoist '
        '--no-shared-workspace-lockfile --no-side-effects-cache --no-side-effects-cache-readonly --no-sort --no-strict-peer-dependencies '
        '--no-strict-ssl --no-unsafe-perm --no-verify-store-integrity --no-virtual-store-only --node-experimental-package-map '
        '--npmrc-auth-file --optimistic-repeat-install --package-import-method --parallel --pm-on-fail --prefer-workspace-packages '
        '--public-hoist-pattern --recursive --registry --reporter --reverse --runtime-on-fail --save-workspace-protocol --shamefully-hoist '
        '--shared-workspace-lockfile --side-effects-cache --side-effects-cache-readonly --silent --sort --state-dir --store-dir --stream '
        '--strict-peer-dependencies --strict-ssl --test-pattern --trust-policy --trust-policy-exclude --trust-policy-ignore-after '
        '--unsafe-perm --use-stderr --userconfig --verify-store-integrity --virtual-store-dir --virtual-store-only --workspace-concurrency '
        '--workspace-packages --workspace-root --yes -C -F -r -s -w -y'}),
 (['pnpm update', 'pnpm up', 'pnpm upgrade'],
  {'1': '--aggregate-output --allow-unused-patches --auto-dedupe --cache-dir --changed-files-ignore-pattern --child-concurrency --color '
        '--dangerously-allow-all-builds --dir --engine-strict --env-file --fail-if-no-match --filter --filter-prod --force-legacy-deploy '
        '--frozen-lockfile --frozen-store --global-dir --hoist --hoist-pattern --http-proxy --https-proxy --ignore-workspace '
        '--include-workspace-root --link-workspace-packages --local-address --lockfile --lockfile-include-tarball-url --loglevel '
        '--merge-git-branch-lockfiles --merge-git-branch-lockfiles-branch-pattern --minimum-release-age --minimum-release-age-exclude '
        '--modules-dir --no-allow-unused-patches --no-auto-dedupe --no-dangerously-allow-all-builds --no-engine-strict '
        '--no-fail-if-no-match --no-force-legacy-deploy --no-frozen-lockfile --no-frozen-store --no-hoist --no-include-workspace-root '
        '--no-link-workspace-packages --no-lockfile --no-lockfile-include-tarball-url --no-merge-git-branch-lockfiles '
        '--no-node-experimental-package-map --no-offline --no-optimistic-repeat-install --no-prefer-frozen-lockfile --no-prefer-offline '
        '--no-prefer-workspace-packages --no-progress --no-proxy --no-save-workspace-protocol --no-shamefully-hoist '
        '--no-shared-workspace-lockfile --no-side-effects-cache --no-side-effects-cache-readonly --no-sort --no-strict-peer-dependencies '
        '--no-strict-ssl --no-trust-lockfile --no-unsafe-perm --no-verify-store-integrity --no-virtual-store-only '
        '--node-experimental-package-map --node-linker --npmrc-auth-file --offline --optimistic-repeat-install --package-import-method '
        '--parallel --pm-on-fail --prefer-frozen-lockfile --prefer-offline --prefer-workspace-packages --public-hoist-pattern --recursive '
        '--registry --reporter --reverse --runtime-on-fail --save-workspace-protocol --shamefully-hoist --shared-workspace-lockfile '
        '--side-effects-cache --side-effects-cache-readonly --silent --sort --state-dir --store-dir --stream --strict-peer-dependencies '
        '--strict-ssl --test-pattern --trust-lockfile --trust-policy --trust-policy-exclude --trust-policy-ignore-after --unsafe-perm '
        '--use-stderr --userconfig --verify-store-integrity --virtual-store-dir --virtual-store-only --workspace-concurrency '
        '--workspace-packages --workspace-root --yes -C -F -r -s -w -y'}),
 (['pnpm outdated',
   'pnpm audit',
   'pnpm change',
   'pnpm version',
   'pnpm lane',
   'pnpm licenses',
   'pnpm fund',
   'pnpm why',
   'pnpm view',
   'pnpm whoami',
   'pnpm deprecate',
   'pnpm undeprecate',
   'pnpm unpublish',
   'pnpm star',
   'pnpm unstar',
   'pnpm stars',
   'pnpm ping',
   'pnpm search',
   'pnpm pack',
   'pnpm patch',
   'pnpm patch-commit',
   'pnpm patch-remove',
   'pnpm set-script',
   'pnpm run',
   'pnpm exec',
   'pnpm dlx',
   'pnpm create',
   'pnpm bin',
   'pnpm root',
   'pnpm prefix',
   'pnpm get',
   'pnpm set',
   'pnpm pack-app',
   'pnpm cat-file',
   'pnpm cat-index',
   'pnpm ignored-builds',
   'pnpm approve-builds',
   'pnpm approve',
   'pnpm link',
   'pnpm import',
   'pnpm licences',
   'pnpm info',
   'pnpm show',
   'pnpm v',
   'pnpm s',
   'pnpm se',
   'pnpm find',
   'pnpm ss',
   'pnpm run-script',
   'pnpm ln'],
  {'1': '--aggregate-output --allow-unused-patches --auto-dedupe --cache-dir --changed-files-ignore-pattern --child-concurrency --color '
        '--dangerously-allow-all-builds --dir --engine-strict --env-file --fail-if-no-match --filter --filter-prod --force-legacy-deploy '
        '--frozen-lockfile --frozen-store --global-dir --hoist --hoist-pattern --http-proxy --https-proxy --ignore-pnpmfile '
        '--ignore-scripts --ignore-workspace --include-workspace-root --link-workspace-packages --local-address --lockfile --lockfile-dir '
        '--lockfile-include-tarball-url --lockfile-only --loglevel --merge-git-branch-lockfiles '
        '--merge-git-branch-lockfiles-branch-pattern --minimum-release-age --minimum-release-age-exclude --modules-dir '
        '--no-allow-unused-patches --no-auto-dedupe --no-dangerously-allow-all-builds --no-engine-strict --no-fail-if-no-match '
        '--no-force-legacy-deploy --no-frozen-lockfile --no-frozen-store --no-hoist --no-ignore-pnpmfile --no-ignore-scripts '
        '--no-include-workspace-root --no-link-workspace-packages --no-lockfile --no-lockfile-include-tarball-url --no-lockfile-only '
        '--no-merge-git-branch-lockfiles --no-node-experimental-package-map --no-offline --no-optimistic-repeat-install '
        '--no-prefer-frozen-lockfile --no-prefer-offline --no-prefer-workspace-packages --no-progress --no-proxy '
        '--no-save-workspace-protocol --no-shamefully-hoist --no-shared-workspace-lockfile --no-side-effects-cache '
        '--no-side-effects-cache-readonly --no-sort --no-strict-peer-dependencies --no-strict-ssl --no-trust-lockfile --no-unsafe-perm '
        '--no-verify-store-integrity --no-virtual-store-only --node-experimental-package-map --node-linker --npmrc-auth-file --offline '
        '--optimistic-repeat-install --package-import-method --parallel --pm-on-fail --prefer-frozen-lockfile --prefer-offline '
        '--prefer-workspace-packages --public-hoist-pattern --recursive --registry --reporter --reverse --runtime-on-fail '
        '--save-workspace-protocol --shamefully-hoist --shared-workspace-lockfile --side-effects-cache --side-effects-cache-readonly '
        '--silent --sort --state-dir --store-dir --stream --strict-peer-dependencies --strict-ssl --test-pattern --trust-lockfile '
        '--trust-policy --trust-policy-exclude --trust-policy-ignore-after --unsafe-perm --use-stderr --userconfig '
        '--verify-store-integrity --virtual-store-dir --virtual-store-only --workspace-concurrency --workspace-packages --workspace-root '
        '--yes -C -F -r -s -w -y'}),
 (['pnpm list', 'pnpm ll', 'pnpm sbom', 'pnpm peers', 'pnpm ls', 'pnpm la'],
  {'1': '--aggregate-output --allow-unused-patches --auto-dedupe --cache-dir --changed-files-ignore-pattern --child-concurrency --color '
        '--dangerously-allow-all-builds --dir --engine-strict --env-file --fail-if-no-match --filter --filter-prod --force-legacy-deploy '
        '--frozen-lockfile --frozen-store --global-dir --hoist --hoist-pattern --http-proxy --https-proxy --ignore-pnpmfile '
        '--ignore-scripts --ignore-workspace --include-workspace-root --link-workspace-packages --local-address --lockfile --lockfile-dir '
        '--lockfile-include-tarball-url --loglevel --merge-git-branch-lockfiles --merge-git-branch-lockfiles-branch-pattern '
        '--minimum-release-age --minimum-release-age-exclude --modules-dir --no-allow-unused-patches --no-auto-dedupe '
        '--no-dangerously-allow-all-builds --no-engine-strict --no-fail-if-no-match --no-force-legacy-deploy --no-frozen-lockfile '
        '--no-frozen-store --no-hoist --no-ignore-pnpmfile --no-ignore-scripts --no-include-workspace-root --no-link-workspace-packages '
        '--no-lockfile --no-lockfile-include-tarball-url --no-merge-git-branch-lockfiles --no-node-experimental-package-map --no-offline '
        '--no-optimistic-repeat-install --no-prefer-frozen-lockfile --no-prefer-offline --no-prefer-workspace-packages --no-progress '
        '--no-proxy --no-save-workspace-protocol --no-shamefully-hoist --no-shared-workspace-lockfile --no-side-effects-cache '
        '--no-side-effects-cache-readonly --no-sort --no-strict-peer-dependencies --no-strict-ssl --no-trust-lockfile --no-unsafe-perm '
        '--no-verify-store-integrity --no-virtual-store-only --node-experimental-package-map --node-linker --npmrc-auth-file --offline '
        '--optimistic-repeat-install --package-import-method --parallel --pm-on-fail --prefer-frozen-lockfile --prefer-offline '
        '--prefer-workspace-packages --public-hoist-pattern --recursive --registry --reporter --reverse --runtime-on-fail '
        '--save-workspace-protocol --shamefully-hoist --shared-workspace-lockfile --side-effects-cache --side-effects-cache-readonly '
        '--silent --sort --state-dir --store-dir --stream --strict-peer-dependencies --strict-ssl --test-pattern --trust-lockfile '
        '--trust-policy --trust-policy-exclude --trust-policy-ignore-after --unsafe-perm --use-stderr --userconfig '
        '--verify-store-integrity --virtual-store-dir --virtual-store-only --workspace-concurrency --workspace-packages --workspace-root '
        '--yes -C -F -r -s -w -y'}),
 (['pnpm publish', 'pnpm prune'],
  {'1': '--aggregate-output --allow-unused-patches --auto-dedupe --cache-dir --changed-files-ignore-pattern --child-concurrency --color '
        '--dangerously-allow-all-builds --dir --engine-strict --env-file --fail-if-no-match --filter --filter-prod --force-legacy-deploy '
        '--frozen-lockfile --frozen-store --global-dir --hoist --hoist-pattern --http-proxy --https-proxy --ignore-pnpmfile '
        '--ignore-workspace --include-workspace-root --link-workspace-packages --local-address --lockfile --lockfile-dir '
        '--lockfile-include-tarball-url --lockfile-only --loglevel --merge-git-branch-lockfiles '
        '--merge-git-branch-lockfiles-branch-pattern --minimum-release-age --minimum-release-age-exclude --modules-dir '
        '--no-allow-unused-patches --no-auto-dedupe --no-dangerously-allow-all-builds --no-engine-strict --no-fail-if-no-match '
        '--no-force-legacy-deploy --no-frozen-lockfile --no-frozen-store --no-hoist --no-ignore-pnpmfile --no-include-workspace-root '
        '--no-link-workspace-packages --no-lockfile --no-lockfile-include-tarball-url --no-lockfile-only --no-merge-git-branch-lockfiles '
        '--no-node-experimental-package-map --no-offline --no-optimistic-repeat-install --no-prefer-frozen-lockfile --no-prefer-offline '
        '--no-prefer-workspace-packages --no-progress --no-proxy --no-save-workspace-protocol --no-shamefully-hoist '
        '--no-shared-workspace-lockfile --no-side-effects-cache --no-side-effects-cache-readonly --no-sort --no-strict-peer-dependencies '
        '--no-strict-ssl --no-trust-lockfile --no-unsafe-perm --no-verify-store-integrity --no-virtual-store-only '
        '--node-experimental-package-map --node-linker --npmrc-auth-file --offline --optimistic-repeat-install --package-import-method '
        '--parallel --pm-on-fail --prefer-frozen-lockfile --prefer-offline --prefer-workspace-packages --public-hoist-pattern --recursive '
        '--registry --reporter --reverse --runtime-on-fail --save-workspace-protocol --shamefully-hoist --shared-workspace-lockfile '
        '--side-effects-cache --side-effects-cache-readonly --silent --sort --state-dir --store-dir --stream --strict-peer-dependencies '
        '--strict-ssl --test-pattern --trust-lockfile --trust-policy --trust-policy-exclude --trust-policy-ignore-after --unsafe-perm '
        '--use-stderr --userconfig --verify-store-integrity --virtual-store-dir --virtual-store-only --workspace-concurrency '
        '--workspace-packages --workspace-root --yes -C -F -r -s -w -y'}),
 (['pnpm remove', 'pnpm uninstall', 'pnpm rm', 'pnpm un', 'pnpm uni'],
  {'1': '--aggregate-output --allow-unused-patches --auto-dedupe --cache-dir --changed-files-ignore-pattern --child-concurrency --color '
        '--dangerously-allow-all-builds --dir --engine-strict --env-file --fail-if-no-match --filter --filter-prod --force-legacy-deploy '
        '--frozen-lockfile --frozen-store --global-dir --hoist --hoist-pattern --http-proxy --https-proxy --ignore-pnpmfile '
        '--ignore-scripts --ignore-workspace --include-workspace-root --link-workspace-packages --local-address --lockfile '
        '--lockfile-include-tarball-url --loglevel --merge-git-branch-lockfiles --merge-git-branch-lockfiles-branch-pattern '
        '--minimum-release-age --minimum-release-age-exclude --modules-dir --no-allow-unused-patches --no-auto-dedupe '
        '--no-dangerously-allow-all-builds --no-engine-strict --no-fail-if-no-match --no-force-legacy-deploy --no-frozen-lockfile '
        '--no-frozen-store --no-hoist --no-ignore-pnpmfile --no-ignore-scripts --no-include-workspace-root --no-link-workspace-packages '
        '--no-lockfile --no-lockfile-include-tarball-url --no-merge-git-branch-lockfiles --no-node-experimental-package-map --no-offline '
        '--no-optimistic-repeat-install --no-prefer-frozen-lockfile --no-prefer-offline --no-prefer-workspace-packages --no-progress '
        '--no-proxy --no-save-workspace-protocol --no-shamefully-hoist --no-shared-workspace-lockfile --no-side-effects-cache '
        '--no-side-effects-cache-readonly --no-sort --no-strict-peer-dependencies --no-strict-ssl --no-unsafe-perm '
        '--no-verify-store-integrity --no-virtual-store-only --node-experimental-package-map --node-linker --npmrc-auth-file --offline '
        '--optimistic-repeat-install --package-import-method --parallel --pm-on-fail --prefer-frozen-lockfile --prefer-offline '
        '--prefer-workspace-packages --public-hoist-pattern --recursive --registry --reporter --reverse --runtime-on-fail '
        '--save-workspace-protocol --shamefully-hoist --shared-workspace-lockfile --side-effects-cache --side-effects-cache-readonly '
        '--silent --sort --state-dir --store-dir --stream --strict-peer-dependencies --strict-ssl --test-pattern --trust-policy '
        '--trust-policy-exclude --trust-policy-ignore-after --unsafe-perm --use-stderr --userconfig --verify-store-integrity '
        '--virtual-store-dir --virtual-store-only --workspace-concurrency --workspace-packages --workspace-root --yes -C -F -r -s -w -y'}),
 (['pnpm dedupe'],
  {'1': '--aggregate-output --allow-unused-patches --auto-dedupe --cache-dir --changed-files-ignore-pattern --child-concurrency --color '
        '--dangerously-allow-all-builds --dir --engine-strict --env-file --fail-if-no-match --filter --filter-prod --force-legacy-deploy '
        '--frozen-lockfile --frozen-store --global-dir --hoist --hoist-pattern --http-proxy --https-proxy --ignore-workspace '
        '--include-workspace-root --link-workspace-packages --local-address --lockfile --lockfile-dir --lockfile-include-tarball-url '
        '--loglevel --merge-git-branch-lockfiles --merge-git-branch-lockfiles-branch-pattern --minimum-release-age '
        '--minimum-release-age-exclude --modules-dir --no-allow-unused-patches --no-auto-dedupe --no-dangerously-allow-all-builds '
        '--no-engine-strict --no-fail-if-no-match --no-force-legacy-deploy --no-frozen-lockfile --no-frozen-store --no-hoist '
        '--no-include-workspace-root --no-link-workspace-packages --no-lockfile --no-lockfile-include-tarball-url '
        '--no-merge-git-branch-lockfiles --no-node-experimental-package-map --no-optimistic-repeat-install --no-prefer-frozen-lockfile '
        '--no-prefer-workspace-packages --no-progress --no-proxy --no-save-workspace-protocol --no-shamefully-hoist '
        '--no-shared-workspace-lockfile --no-side-effects-cache --no-side-effects-cache-readonly --no-sort --no-strict-peer-dependencies '
        '--no-strict-ssl --no-trust-lockfile --no-unsafe-perm --no-verify-store-integrity --no-virtual-store-only '
        '--node-experimental-package-map --node-linker --npmrc-auth-file --optimistic-repeat-install --package-import-method --parallel '
        '--pm-on-fail --prefer-frozen-lockfile --prefer-workspace-packages --public-hoist-pattern --recursive --registry --reporter '
        '--reverse --runtime-on-fail --save-workspace-protocol --shamefully-hoist --shared-workspace-lockfile --side-effects-cache '
        '--side-effects-cache-readonly --silent --sort --state-dir --store-dir --stream --strict-peer-dependencies --strict-ssl '
        '--test-pattern --trust-lockfile --trust-policy --trust-policy-exclude --trust-policy-ignore-after --unsafe-perm --use-stderr '
        '--userconfig --verify-store-integrity --virtual-store-dir --virtual-store-only --workspace-concurrency --workspace-packages '
        '--workspace-root --yes -C -F -r -s -w -y'}),
 (['pnpm fetch', 'pnpm unlink', 'pnpm dislink'],
  {'1': '--aggregate-output --allow-unused-patches --auto-dedupe --cache-dir --changed-files-ignore-pattern --child-concurrency --color '
        '--dangerously-allow-all-builds --dir --engine-strict --env-file --fail-if-no-match --filter --filter-prod --force-legacy-deploy '
        '--frozen-lockfile --frozen-store --global-dir --hoist --hoist-pattern --http-proxy --https-proxy --ignore-scripts '
        '--ignore-workspace --include-workspace-root --link-workspace-packages --local-address --lockfile --lockfile-dir '
        '--lockfile-include-tarball-url --lockfile-only --loglevel --merge-git-branch-lockfiles '
        '--merge-git-branch-lockfiles-branch-pattern --minimum-release-age --minimum-release-age-exclude --modules-dir '
        '--no-allow-unused-patches --no-auto-dedupe --no-dangerously-allow-all-builds --no-engine-strict --no-fail-if-no-match '
        '--no-force-legacy-deploy --no-frozen-lockfile --no-frozen-store --no-hoist --no-ignore-scripts --no-include-workspace-root '
        '--no-link-workspace-packages --no-lockfile --no-lockfile-include-tarball-url --no-lockfile-only --no-merge-git-branch-lockfiles '
        '--no-node-experimental-package-map --no-offline --no-optimistic-repeat-install --no-prefer-frozen-lockfile --no-prefer-offline '
        '--no-prefer-workspace-packages --no-progress --no-proxy --no-save-workspace-protocol --no-shamefully-hoist '
        '--no-shared-workspace-lockfile --no-side-effects-cache --no-side-effects-cache-readonly --no-sort --no-strict-peer-dependencies '
        '--no-strict-ssl --no-trust-lockfile --no-unsafe-perm --no-verify-store-integrity --no-virtual-store-only '
        '--node-experimental-package-map --node-linker --npmrc-auth-file --offline --optimistic-repeat-install --package-import-method '
        '--parallel --pm-on-fail --prefer-frozen-lockfile --prefer-offline --prefer-workspace-packages --public-hoist-pattern --recursive '
        '--registry --reporter --reverse --runtime-on-fail --save-workspace-protocol --shamefully-hoist --shared-workspace-lockfile '
        '--side-effects-cache --side-effects-cache-readonly --silent --sort --state-dir --store-dir --stream --strict-peer-dependencies '
        '--strict-ssl --test-pattern --trust-lockfile --trust-policy --trust-policy-exclude --trust-policy-ignore-after --unsafe-perm '
        '--use-stderr --userconfig --verify-store-integrity --virtual-store-dir --virtual-store-only --workspace-concurrency '
        '--workspace-packages --workspace-root --yes -C -F -r -s -w -y'}),
 (['pnpm config set',
   'pnpm config get',
   'pnpm config delete',
   'pnpm config list',
   'pnpm c set',
   'pnpm c get',
   'pnpm c delete',
   'pnpm c list'],
  {'1': '--aggregate-output --allow-unused-patches --auto-dedupe --cache-dir --changed-files-ignore-pattern --child-concurrency --color '
        '--dangerously-allow-all-builds --dir --engine-strict --env-file --fail-if-no-match --filter --filter-prod --force-legacy-deploy '
        '--frozen-lockfile --frozen-store --global-dir --hoist --hoist-pattern --http-proxy --https-proxy --ignore-pnpmfile '
        '--ignore-scripts --ignore-workspace --include-workspace-root --link-workspace-packages --local-address --lockfile --lockfile-dir '
        '--lockfile-include-tarball-url --lockfile-only --loglevel --merge-git-branch-lockfiles '
        '--merge-git-branch-lockfiles-branch-pattern --minimum-release-age --minimum-release-age-exclude --modules-dir '
        '--no-allow-unused-patches --no-auto-dedupe --no-dangerously-allow-all-builds --no-engine-strict --no-fail-if-no-match '
        '--no-force-legacy-deploy --no-frozen-lockfile --no-frozen-store --no-hoist --no-ignore-pnpmfile --no-ignore-scripts '
        '--no-include-workspace-root --no-link-workspace-packages --no-lockfile --no-lockfile-include-tarball-url --no-lockfile-only '
        '--no-merge-git-branch-lockfiles --no-node-experimental-package-map --no-offline --no-optimistic-repeat-install '
        '--no-prefer-frozen-lockfile --no-prefer-offline --no-prefer-workspace-packages --no-progress --no-proxy '
        '--no-save-workspace-protocol --no-shamefully-hoist --no-shared-workspace-lockfile --no-side-effects-cache '
        '--no-side-effects-cache-readonly --no-sort --no-strict-peer-dependencies --no-strict-ssl --no-trust-lockfile --no-unsafe-perm '
        '--no-verify-store-integrity --no-virtual-store-only --node-experimental-package-map --node-linker --npmrc-auth-file --offline '
        '--optimistic-repeat-install --package-import-method --parallel --pm-on-fail --prefer-frozen-lockfile --prefer-offline '
        '--prefer-workspace-packages --public-hoist-pattern --recursive --registry --reporter --reverse --runtime-on-fail '
        '--save-workspace-protocol --shamefully-hoist --shared-workspace-lockfile --side-effects-cache --side-effects-cache-readonly '
        '--silent --sort --state-dir --store-dir --stream --strict-peer-dependencies --strict-ssl --test-pattern --trust-lockfile '
        '--trust-policy --trust-policy-exclude --trust-policy-ignore-after --unsafe-perm --use-stderr --userconfig '
        '--verify-store-integrity --virtual-store-dir --virtual-store-only --workspace-concurrency --workspace-packages --workspace-root '
        '--yes -C -F -r -s -w -y',
   '2': '--aggregate-output --allow-unused-patches --auto-dedupe --cache-dir --changed-files-ignore-pattern --child-concurrency --color '
        '--dangerously-allow-all-builds --dir --engine-strict --env-file --fail-if-no-match --filter --filter-prod --force-legacy-deploy '
        '--frozen-lockfile --frozen-store --global --global-dir --hoist --hoist-pattern --http-proxy --https-proxy --ignore-pnpmfile '
        '--ignore-scripts --ignore-workspace --include-workspace-root --json --link-workspace-packages --local-address --location '
        '--lockfile --lockfile-dir --lockfile-include-tarball-url --lockfile-only --loglevel --merge-git-branch-lockfiles '
        '--merge-git-branch-lockfiles-branch-pattern --minimum-release-age --minimum-release-age-exclude --modules-dir '
        '--no-allow-unused-patches --no-auto-dedupe --no-dangerously-allow-all-builds --no-engine-strict --no-fail-if-no-match '
        '--no-force-legacy-deploy --no-frozen-lockfile --no-frozen-store --no-hoist --no-ignore-pnpmfile --no-ignore-scripts '
        '--no-include-workspace-root --no-link-workspace-packages --no-lockfile --no-lockfile-include-tarball-url --no-lockfile-only '
        '--no-merge-git-branch-lockfiles --no-node-experimental-package-map --no-offline --no-optimistic-repeat-install '
        '--no-prefer-frozen-lockfile --no-prefer-offline --no-prefer-workspace-packages --no-progress --no-proxy '
        '--no-save-workspace-protocol --no-shamefully-hoist --no-shared-workspace-lockfile --no-side-effects-cache '
        '--no-side-effects-cache-readonly --no-sort --no-strict-peer-dependencies --no-strict-ssl --no-trust-lockfile --no-unsafe-perm '
        '--no-verify-store-integrity --no-virtual-store-only --node-experimental-package-map --node-linker --npmrc-auth-file --offline '
        '--optimistic-repeat-install --package-import-method --parallel --pm-on-fail --prefer-frozen-lockfile --prefer-offline '
        '--prefer-workspace-packages --public-hoist-pattern --recursive --registry --reporter --reverse --runtime-on-fail '
        '--save-workspace-protocol --shamefully-hoist --shared-workspace-lockfile --side-effects-cache --side-effects-cache-readonly '
        '--silent --sort --state-dir --store-dir --stream --strict-peer-dependencies --strict-ssl --test-pattern --trust-lockfile '
        '--trust-policy --trust-policy-exclude --trust-policy-ignore-after --unsafe-perm --use-stderr --userconfig '
        '--verify-store-integrity --virtual-store-dir --virtual-store-only --workspace-concurrency --workspace-packages --workspace-root '
        '--yes -C -F -g -r -s -w -y'}),
 (['pnpm pkg get', 'pnpm pkg set', 'pnpm pkg delete', 'pnpm pkg fix'],
  {'1': '--aggregate-output --allow-unused-patches --auto-dedupe --cache-dir --changed-files-ignore-pattern --child-concurrency --color '
        '--dangerously-allow-all-builds --dir --engine-strict --env-file --fail-if-no-match --filter --filter-prod --force-legacy-deploy '
        '--frozen-lockfile --frozen-store --global-dir --hoist --hoist-pattern --http-proxy --https-proxy --ignore-pnpmfile '
        '--ignore-scripts --ignore-workspace --include-workspace-root --link-workspace-packages --local-address --lockfile --lockfile-dir '
        '--lockfile-include-tarball-url --lockfile-only --loglevel --merge-git-branch-lockfiles '
        '--merge-git-branch-lockfiles-branch-pattern --minimum-release-age --minimum-release-age-exclude --modules-dir '
        '--no-allow-unused-patches --no-auto-dedupe --no-dangerously-allow-all-builds --no-engine-strict --no-fail-if-no-match '
        '--no-force-legacy-deploy --no-frozen-lockfile --no-frozen-store --no-hoist --no-ignore-pnpmfile --no-ignore-scripts '
        '--no-include-workspace-root --no-link-workspace-packages --no-lockfile --no-lockfile-include-tarball-url --no-lockfile-only '
        '--no-merge-git-branch-lockfiles --no-node-experimental-package-map --no-offline --no-optimistic-repeat-install '
        '--no-prefer-frozen-lockfile --no-prefer-offline --no-prefer-workspace-packages --no-progress --no-proxy '
        '--no-save-workspace-protocol --no-shamefully-hoist --no-shared-workspace-lockfile --no-side-effects-cache '
        '--no-side-effects-cache-readonly --no-sort --no-strict-peer-dependencies --no-strict-ssl --no-trust-lockfile --no-unsafe-perm '
        '--no-verify-store-integrity --no-virtual-store-only --node-experimental-package-map --node-linker --npmrc-auth-file --offline '
        '--optimistic-repeat-install --package-import-method --parallel --pm-on-fail --prefer-frozen-lockfile --prefer-offline '
        '--prefer-workspace-packages --public-hoist-pattern --recursive --registry --reporter --reverse --runtime-on-fail '
        '--save-workspace-protocol --shamefully-hoist --shared-workspace-lockfile --side-effects-cache --side-effects-cache-readonly '
        '--silent --sort --state-dir --store-dir --stream --strict-peer-dependencies --strict-ssl --test-pattern --trust-lockfile '
        '--trust-policy --trust-policy-exclude --trust-policy-ignore-after --unsafe-perm --use-stderr --userconfig '
        '--verify-store-integrity --virtual-store-dir --virtual-store-only --workspace-concurrency --workspace-packages --workspace-root '
        '--yes -C -F -r -s -w -y',
   '2': '--aggregate-output --allow-unused-patches --auto-dedupe --cache-dir --changed-files-ignore-pattern --child-concurrency --color '
        '--dangerously-allow-all-builds --dir --engine-strict --env-file --fail-if-no-match --filter --filter-prod --force-legacy-deploy '
        '--frozen-lockfile --frozen-store --global-dir --hoist --hoist-pattern --http-proxy --https-proxy --ignore-pnpmfile '
        '--ignore-scripts --ignore-workspace --include-workspace-root --json --link-workspace-packages --local-address --lockfile '
        '--lockfile-dir --lockfile-include-tarball-url --lockfile-only --loglevel --merge-git-branch-lockfiles '
        '--merge-git-branch-lockfiles-branch-pattern --minimum-release-age --minimum-release-age-exclude --modules-dir '
        '--no-allow-unused-patches --no-auto-dedupe --no-dangerously-allow-all-builds --no-engine-strict --no-fail-if-no-match '
        '--no-force-legacy-deploy --no-frozen-lockfile --no-frozen-store --no-hoist --no-ignore-pnpmfile --no-ignore-scripts '
        '--no-include-workspace-root --no-link-workspace-packages --no-lockfile --no-lockfile-include-tarball-url --no-lockfile-only '
        '--no-merge-git-branch-lockfiles --no-node-experimental-package-map --no-offline --no-optimistic-repeat-install '
        '--no-prefer-frozen-lockfile --no-prefer-offline --no-prefer-workspace-packages --no-progress --no-proxy '
        '--no-save-workspace-protocol --no-shamefully-hoist --no-shared-workspace-lockfile --no-side-effects-cache '
        '--no-side-effects-cache-readonly --no-sort --no-strict-peer-dependencies --no-strict-ssl --no-trust-lockfile --no-unsafe-perm '
        '--no-verify-store-integrity --no-virtual-store-only --node-experimental-package-map --node-linker --npmrc-auth-file --offline '
        '--optimistic-repeat-install --package-import-method --parallel --pm-on-fail --prefer-frozen-lockfile --prefer-offline '
        '--prefer-workspace-packages --public-hoist-pattern --recursive --registry --reporter --reverse --runtime-on-fail '
        '--save-workspace-protocol --shamefully-hoist --shared-workspace-lockfile --side-effects-cache --side-effects-cache-readonly '
        '--silent --sort --state-dir --store-dir --stream --strict-peer-dependencies --strict-ssl --test-pattern --trust-lockfile '
        '--trust-policy --trust-policy-exclude --trust-policy-ignore-after --unsafe-perm --use-stderr --userconfig '
        '--verify-store-integrity --virtual-store-dir --virtual-store-only --workspace-concurrency --workspace-packages --workspace-root '
        '--yes -C -F -r -s -w -y'}),
 (['pnpm store status',
   'pnpm store add',
   'pnpm store prune',
   'pnpm store path',
   'pnpm cache list',
   'pnpm cache list-registries',
   'pnpm cache path',
   'pnpm cache view',
   'pnpm cache delete',
   'pnpm cache prune',
   'pnpm catalog migrate',
   'pnpm permissions approve',
   'pnpm permissions list'],
  {'1': '--aggregate-output --allow-unused-patches --auto-dedupe --cache-dir --changed-files-ignore-pattern --child-concurrency --color '
        '--dangerously-allow-all-builds --dir --engine-strict --env-file --fail-if-no-match --filter --filter-prod --force-legacy-deploy '
        '--frozen-lockfile --frozen-store --global-dir --hoist --hoist-pattern --http-proxy --https-proxy --ignore-pnpmfile '
        '--ignore-scripts --ignore-workspace --include-workspace-root --link-workspace-packages --local-address --lockfile --lockfile-dir '
        '--lockfile-include-tarball-url --lockfile-only --loglevel --merge-git-branch-lockfiles '
        '--merge-git-branch-lockfiles-branch-pattern --minimum-release-age --minimum-release-age-exclude --modules-dir '
        '--no-allow-unused-patches --no-auto-dedupe --no-dangerously-allow-all-builds --no-engine-strict --no-fail-if-no-match '
        '--no-force-legacy-deploy --no-frozen-lockfile --no-frozen-store --no-hoist --no-ignore-pnpmfile --no-ignore-scripts '
        '--no-include-workspace-root --no-link-workspace-packages --no-lockfile --no-lockfile-include-tarball-url --no-lockfile-only '
        '--no-merge-git-branch-lockfiles --no-node-experimental-package-map --no-offline --no-optimistic-repeat-install '
        '--no-prefer-frozen-lockfile --no-prefer-offline --no-prefer-workspace-packages --no-progress --no-proxy '
        '--no-save-workspace-protocol --no-shamefully-hoist --no-shared-workspace-lockfile --no-side-effects-cache '
        '--no-side-effects-cache-readonly --no-sort --no-strict-peer-dependencies --no-strict-ssl --no-trust-lockfile --no-unsafe-perm '
        '--no-verify-store-integrity --no-virtual-store-only --node-experimental-package-map --node-linker --npmrc-auth-file --offline '
        '--optimistic-repeat-install --package-import-method --parallel --pm-on-fail --prefer-frozen-lockfile --prefer-offline '
        '--prefer-workspace-packages --public-hoist-pattern --recursive --registry --reporter --reverse --runtime-on-fail '
        '--save-workspace-protocol --shamefully-hoist --shared-workspace-lockfile --side-effects-cache --side-effects-cache-readonly '
        '--silent --sort --state-dir --store-dir --stream --strict-peer-dependencies --strict-ssl --test-pattern --trust-lockfile '
        '--trust-policy --trust-policy-exclude --trust-policy-ignore-after --unsafe-perm --use-stderr --userconfig '
        '--verify-store-integrity --virtual-store-dir --virtual-store-only --workspace-concurrency --workspace-packages --workspace-root '
        '--yes -C -F -r -s -w -y',
   '2': '--aggregate-output --allow-unused-patches --auto-dedupe --cache-dir --changed-files-ignore-pattern --child-concurrency --color '
        '--dangerously-allow-all-builds --dir --engine-strict --env-file --fail-if-no-match --filter --filter-prod --force-legacy-deploy '
        '--frozen-lockfile --frozen-store --global-dir --hoist --hoist-pattern --http-proxy --https-proxy --ignore-pnpmfile '
        '--ignore-scripts --ignore-workspace --include-workspace-root --link-workspace-packages --local-address --lockfile --lockfile-dir '
        '--lockfile-include-tarball-url --lockfile-only --loglevel --merge-git-branch-lockfiles '
        '--merge-git-branch-lockfiles-branch-pattern --minimum-release-age --minimum-release-age-exclude --modules-dir '
        '--no-allow-unused-patches --no-auto-dedupe --no-dangerously-allow-all-builds --no-engine-strict --no-fail-if-no-match '
        '--no-force-legacy-deploy --no-frozen-lockfile --no-frozen-store --no-hoist --no-ignore-pnpmfile --no-ignore-scripts '
        '--no-include-workspace-root --no-link-workspace-packages --no-lockfile --no-lockfile-include-tarball-url --no-lockfile-only '
        '--no-merge-git-branch-lockfiles --no-node-experimental-package-map --no-offline --no-optimistic-repeat-install '
        '--no-prefer-frozen-lockfile --no-prefer-offline --no-prefer-workspace-packages --no-progress --no-proxy '
        '--no-save-workspace-protocol --no-shamefully-hoist --no-shared-workspace-lockfile --no-side-effects-cache '
        '--no-side-effects-cache-readonly --no-sort --no-strict-peer-dependencies --no-strict-ssl --no-trust-lockfile --no-unsafe-perm '
        '--no-verify-store-integrity --no-virtual-store-only --node-experimental-package-map --node-linker --npmrc-auth-file --offline '
        '--optimistic-repeat-install --package-import-method --parallel --pm-on-fail --prefer-frozen-lockfile --prefer-offline '
        '--prefer-workspace-packages --public-hoist-pattern --recursive --registry --reporter --reverse --runtime-on-fail '
        '--save-workspace-protocol --shamefully-hoist --shared-workspace-lockfile --side-effects-cache --side-effects-cache-readonly '
        '--silent --sort --state-dir --store-dir --stream --strict-peer-dependencies --strict-ssl --test-pattern --trust-lockfile '
        '--trust-policy --trust-policy-exclude --trust-policy-ignore-after --unsafe-perm --use-stderr --userconfig '
        '--verify-store-integrity --virtual-store-dir --virtual-store-only --workspace-concurrency --workspace-packages --workspace-root '
        '--yes -C -F -r -s -w -y'})]
_SOURCES = ('https://registry.npmjs.org/@pnpm/exe.linux-x64/-/exe.linux-x64-12.30.1.tgz', 'https://github.com/pnpm/pnpm/blob/10cf4b1edaee08df8578e4fe84a60e9a42dfcd12/pnpm/crates/cli/src/config_overrides/tokens.rs', 'https://github.com/pnpm/pnpm/blob/10cf4b1edaee08df8578e4fe84a60e9a42dfcd12/pnpm/crates/cli/src/shorthands.rs', 'https://github.com/pnpm/pnpm/tree/10cf4b1edaee08df8578e4fe84a60e9a42dfcd12/pnpm/crates/cli')

_COMMANDS = {name: _COMMON + " " + extra for names, extra in _COMMAND_GROUPS for name in names}
PNPM12_PRESETS = {"pnpm-12.30.1": {
    "commands": _COMMANDS,
    "aliases": {name: {**_ALIASES, **extra} for names, extra in _ALIAS_GROUPS for name in names},
    "sources": {name: _SOURCES for name in _COMMANDS},
}}
PNPM12_ROUTES = {name: {int(i): options.split() for i,options in positions.items()}
                 for names,positions in _ROUTE_GROUPS for name in names}
