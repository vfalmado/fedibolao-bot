const test = require('node:test')
const assert = require('node:assert/strict')
const {apurar, identificar, backup} = require('../planilhas/FediBolao')

function dados() {
  return {
    CONFIG: [['lf-2027', 'Lotofácil', '3,50', '2027-09-07', 'PENDENTE', 'privado']],
    PARTICIPANTES: [['@ana@rede.test', 'Nome privado', 'P-1'], ['@bia@rede.test', 'Outro nome', 'P-2']],
    PAGAMENTOS: [], APOSTAS: [], PREMIACOES: [], REPASSES: []
  }
}

const pix = (n, valor, id = 'P-1') => [n, id, 'pix-' + n, valor, 'sim', true, true, 'privado', 'sigilo', '2027-08-20']
const resumo = d => Object.fromEntries(apurar(d).publico.RESUMO)

test('modelo limpo, preço inválido e identificadores estáveis', () => {
  const d = dados()
  assert.equal(resumo(d).Participantes, 0)
  const linhas = [['@abc@rede.test'], ['@def@rede.test']]
  let i = 0
  identificar(linhas, () => ++i)
  identificar(linhas.reverse(), () => ++i)
  assert.equal(linhas[0][2], 'P-2')
  d.CONFIG[0][2] = 0
  assert.throws(() => apurar(d), /preço/)
})

test('mínimo inclusivo, adicionais e pendências ordenados por sequência', () => {
  const d = dados()
  d.PAGAMENTOS = [pix(3, '0,01'), pix(2, 3.5), pix(1, 3.49), pix(4, 0), pix(5, 15)]
  d.PAGAMENTOS[4][5] = false
  assert.equal(resumo(d).Contribuições, 3.51)
  assert.equal(resumo(d).Pagamentos, 2)
  assert.equal(apurar(d).interno.AUDITORIA.length, 4)
  d.PAGAMENTOS[4][5] = true
  assert.equal(resumo(d).Contribuições, 18.51)
})

test('valores iguais com Pix diferentes, Pix repetido e perfis duplicados', () => {
  const d = dados()
  d.PAGAMENTOS = [pix(1, 10), pix(2, 10), pix(3, 10)]
  d.PAGAMENTOS[2][2] = 'pix-1'
  assert.equal(resumo(d).Contribuições, 20)
  assert.equal(resumo(d).Participantes, 1)
  assert.equal(apurar(d).interno.AUDITORIA[1][2], 'Pix duplicado')
  d.PARTICIPANTES[1][0] = '@ANA@rede.test'
  assert.throws(() => apurar(d), /duplicado/)
})

test('R$ 440 e aporte só após conciliação', () => {
  const d = dados()
  d.PAGAMENTOS = [pix(1, 440), pix(2, 1, 'APORTE')]
  d.PAGAMENTOS[1][5] = false
  assert.equal(resumo(d)['Jogos possíveis'], 125)
  assert.equal(resumo(d)['Resíduo'], 2.5)
  assert.equal(resumo(d)['Aporte necessário'], 1)
  d.PAGAMENTOS[1][5] = true
  assert.equal(resumo(d)['Jogos possíveis'], 126)
  assert.equal(resumo(d)['Aporte necessário'], 0)
  assert.equal(resumo(d).Participantes, 1)
  assert.equal(resumo(d).Pagamentos, 1)
  d.APOSTAS = [[123, 126, 441, 'sigilo']]
  assert.equal(resumo(d).Saldo, 0)
  assert.equal(resumo(d)['Jogos realizados'], 126)
  d.APOSTAS.push([123, 1, 3.5, 'outro'])
  assert.match(JSON.stringify(apurar(d).interno), /excedido/)
})

test('divisão igualitária, aprovação, centavos e repasse', () => {
  const d = dados()
  d.PARTICIPANTES.push(['@caio@rede.test', '', 'P-3'])
  d.PAGAMENTOS = [pix(1, 3.5), pix(2, 100, 'P-2'), pix(3, 7, 'P-3'), pix(4, 5, 'P-3')]
  d.PREMIACOES = [['p1', 100, true], ['p2', 30, false]]
  assert.equal(apurar(d).publico.RATEIO.length, 1)
  d.CONFIG[0][4] = 'DISTRIBUIR'
  d.REPASSES = [['P-2', 33.33, 'sigilo']]
  d.PARTICIPANTES.reverse()
  const r = apurar(d)
  assert.deepEqual(r.publico.RATEIO.slice(1).map(x => x[1]), [33.34, 33.33, 33.33])
  assert.equal(r.interno.RATEIO[2][4], 0)
  assert.doesNotMatch(JSON.stringify(r.publico), /sigilo|privado|pix-|P-1|Outro nome/)
})

test('prêmio pequeno sem limite arbitrário', () => {
  const d = dados()
  d.PREMIACOES = [['p1', 10, true]]
  d.PARTICIPANTES = []
  for (let i = 1; i <= 100; i++) {
    d.PARTICIPANTES.push(['@a' + i + '@rede.test', '', 'P-' + i])
    d.PAGAMENTOS.push(pix(i, 4, 'P-' + i))
  }
  d.CONFIG[0][4] = 'DISTRIBUIR'
  assert.equal(apurar(d).publico.RATEIO[100][1], 0.1)
  d.CONFIG[0][4] = 'INVIAVEL'
  d.CONFIG[0][5] = ''
  assert.throws(() => apurar(d), /justificativa/)
  d.CONFIG[0][5] = 'Decisão e destino privados'
  assert.equal(apurar(d).publico.RATEIO.length, 1)
})

test('backup restrito, retenção e restauração de edição fictícia', () => {
  const d = dados()
  d.PAGAMENTOS = [pix(1, 15)]
  let copia, removida = false
  const antigo = {getName: () => 'copia-abc-1', getDateCreated: () => new Date(0),
    setTrashed: () => { removida = true }}
  const pasta = {getSharingAccess: () => 'restrito', getEditors: () => [], getViewers: () => [],
    getId: () => 'destino', getFiles: () => ({hasNext: () => !removida, next: () => antigo})}
  global.SpreadsheetApp = {getActiveSpreadsheet: () => ({getId: () => 'abc'})}
  global.PropertiesService = {getDocumentProperties: () => ({getProperty: () => '', setProperty() {}})}
  global.DriveApp = {Access: {PRIVATE: 'restrito'}, createFolder: () => pasta,
    getFileById: () => ({getSharingAccess: () => 'restrito', makeCopy: () => { copia = JSON.stringify(d) }})}
  backup()
  d.PAGAMENTOS = []
  assert.equal(resumo(JSON.parse(copia)).Arrecadação, 15)
  assert.ok(removida)
  pasta.getViewers = () => ['externo']
  assert.throws(backup, /exclusiva/)
})

test('adaptador de planilhas grava apenas abas e colunas públicas no destino', () => {
  const vm = require('node:vm')
  const {readFileSync} = require('node:fs')
  const {ENTRADAS} = require('../planilhas/FediBolao')
  const d = dados()
  d.PAGAMENTOS = [pix(1, 10)]
  const gravado = {}
  const livro = (id, destino) => ({
    getId: () => id,
    getSpreadsheetTimeZone: () => 'America/Sao_Paulo',
    getSheets: () => [],
    getSheetByName(nome) {
      if (nome === '_CONTROLE') return null
      const range = new Proxy({}, {get: (_, chave) => (...args) => {
        if (chave === 'setValues' && destino) gravado[nome] = args[0]
        return range
      }})
      return new Proxy({}, {get: (_, chave) => () => {
        if (chave === 'getDataRange') return {getValues: () => [ENTRADAS[nome], ...d[nome]]}
        if (chave === 'getRange') return range
        return 1000
      }})
    }
  })
  const ctx = {
    Utilities: {formatDate: () => '2027-08-22', ...util},
    SpreadsheetApp: {getActiveSpreadsheet: () => livro('privado', false),
      openById: () => livro('publico', true), flush() {}},
    DriveApp: {Access: {PRIVATE: 'restrito'}, getFileById: () => ({getSharingAccess: () => 'restrito'})},
    PropertiesService: {getDocumentProperties: () => ({getProperty: () => 'publico'})},
    LockService: {getDocumentLock: () => ({waitLock() {}, releaseLock() {}})}
  }
  vm.runInNewContext(readFileSync('planilhas/FediBolao.js', 'utf8') + '\natualizar(true)', ctx)
  assert.deepEqual(JSON.parse(JSON.stringify(gravado)), apurar(d, new Date(gravado.BOT[7][1])).publico)
  assert.doesNotMatch(JSON.stringify(gravado), /Nome privado|sigilo|pix-1|P-1/)
})

const util = {computeDigest: (_, s) => s, base64EncodeWebSafe: s => s, DigestAlgorithm: {}}
test('datas civis, prazo inclusivo e aporte após o fechamento', () => {
  const {janela} = require('../planilhas/FediBolao')
  assert.equal(janela('31/12/2027').inicio, '2027-11-30')
  assert.equal(janela('2028-03-31').inicio, '2028-02-29')
  const d = dados()
  d.PAGAMENTOS = ['', '2027-08-06', '31/02/2027', '2027-09-04', '2027-08-07', '03/09/2027',
    '2027-09-08', '2027-09-07'].map((dia, i) => {
    const p = i < 6 ? pix(i + 1, 4) : pix(i + 1, 2.5, 'APORTE')
    p[9] = dia
    return p
  })
  assert.equal(resumo(d).Arrecadação, 10.5)
  assert.equal(apurar(d).interno.AUDITORIA.length, 6)
})

test('fechamento e aprovação persistem mesmo com repasses', () => {
  global.Utilities = util
  const {selos} = require('../planilhas/FediBolao')
  const d = dados()
  d.PAGAMENTOS = [pix(1, 4)]
  const validar = (antigos, confirmar = true) => selos(d, apurar(d), '2027-09-04', antigos, confirmar)
  assert.throws(() => validar([], false), /Recalcular/)
  const fechamento = validar([])
  d.PAGAMENTOS.push(pix(2, 4, 'P-2'))
  assert.throws(() => validar(fechamento), /Lista/)
  d.PAGAMENTOS.pop()
  d.CONFIG[0][4] = 'DISTRIBUIR'
  d.PREMIACOES = [['p', 100, true]]
  const aprovado = validar(fechamento)
  d.REPASSES.push(['P-1', 10, 'doc'])
  assert.deepEqual(validar(aprovado), aprovado)
  d.PREMIACOES[0][1] = 150
  assert.throws(() => validar(aprovado), /Rateio/)
})
