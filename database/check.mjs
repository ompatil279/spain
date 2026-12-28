import {readFile} from 'node:fs/promises';
import {PGlite} from '@electric-sql/pglite';
import {postgis} from '@electric-sql/pglite-postgis';

const db = new PGlite({extensions: {postgis}});
try {
  for (const name of ['001.sql','002.sql','003.sql','004.sql','check.sql','check_control.sql']) {
    await db.exec(await readFile(new URL(name, import.meta.url), 'utf8'));
  }
  const result = await db.query('select postgis_version(), count(*)::int as remaining from urbanx_v1.source_manifest');
  if (result.rows[0].remaining !== 0) throw Error('test transaction leaked');
  console.log(result.rows[0]);
} catch (error) {
  console.error(error.message, error.position);
  process.exitCode = 1;
} finally {
  await db.close();
}
