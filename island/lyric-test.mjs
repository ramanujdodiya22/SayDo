import assert from 'node:assert/strict'
import {parseLyrics,findLyrics,position,metadata} from './lyrics.mjs'
const song={title:'North - Sunrise (Official Video)',artist:'Record Label',end:120}
assert.deepEqual(metadata(song),{title:'Sunrise',artist:'North'})
const syncedLyrics='[00:01.50][00:10.00]first\n[00:05.125]second'
assert.deepEqual(parseLyrics(syncedLyrics),[[1.5,'first'],[5.125,'second'],[10,'first']])
const request=async()=>JSON.stringify([{name:'Wrong title',artistName:'North',syncedLyrics:'[00:00]wrong'},{name:'Sunrise',artistName:'North',syncedLyrics}])
assert.deepEqual(await findLyrics(song,request),parseLyrics(syncedLyrics))
assert.deepEqual(await findLyrics(song,async()=>'[]'),[])
assert.equal(position({pos:3,sample:200,playing:true},700),3.5)
assert.equal(position({pos:3,sample:200,playing:false},700),3)
assert.equal(position({pos:2,sample:500,playing:true},700),2.2)
console.log('Timed lyrics, metadata, pause, seek and fallback passed')
