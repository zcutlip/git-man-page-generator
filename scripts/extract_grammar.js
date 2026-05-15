/*!
 * Grammar extraction script for git-man-page-generator.
 *
 * Run from the Python project root:
 *   node scripts/extract_grammar.js > grammar.json
 *
 * Requires the legacy repo at ../git-man-page-generator-legacy
 * with submodules initialized.
 */

var Baba = require('../../git-man-page-generator-legacy/app/assets/js/baba/src/baba.js');
require('../../git-man-page-generator-legacy/app/assets/js/baba/src/grammar/common.js')(Baba);
require('../../git-man-page-generator-legacy/app/assets/js/baba/src/grammar/git-manual.js')(Baba);

var parser = new Baba.Parser('git-manual');
var grammar = parser.grammar.grammar;

// Verify: no function values in grammar data (would break JSON)
function checkNoFunctions(obj, path) {
    if (typeof obj === 'function') throw new Error('Function at: ' + path);
    if (Array.isArray(obj)) obj.forEach(function(v,i) { checkNoFunctions(v, path+'['+i+']'); });
    else if (obj && typeof obj === 'object')
        Object.keys(obj).forEach(function(k) { checkNoFunctions(obj[k], path+'.'+k); });
}
checkNoFunctions(grammar, 'grammar');

process.stdout.write(JSON.stringify(grammar, null, 2));
