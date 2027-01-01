// Núcleo independente do Drive. Valores internos sempre em centavos.
const ENTRADAS = {
  CONFIG: ['Edição', 'Modalidade', 'Preço por jogo', 'Data limite das apostas', 'Decisão', 'Justificativa e destino (privado)'],
  PARTICIPANTES: ['Perfil', 'Nome privado', 'ID permanente'],
  PAGAMENTOS: ['Ordem', 'ID participante ou APORTE', 'Transação Pix', 'Valor', 'Comprovante recebido', 'Conciliado', 'Aviso enviado', 'Pagador privado', 'Referência privada', 'Data de recebimento'],
  APOSTAS: ['Concurso', 'Jogos', 'Custo', 'Comprovante privado'],
  PREMIACOES: ['Identificador', 'Prêmio líquido', 'Recebido'],
  REPASSES: ['ID participante', 'Valor pago', 'Comprovante privado']
}

function exigir(ok, mensagem) {
  if (!ok) throw Error(mensagem)
}

function centavos(valor) {
  const s = String(valor).trim().replace(',', '.')
  if (!/^\d+(\.\d{1,2})?$/.test(s)) return 0
  const n = Math.round(Number(s) * 100)
  return Number.isSafeInteger(n) ? n : 0
}

function sim(valor) {
  return valor === true || String(valor).trim().toLowerCase() === 'sim'
}

function identificar(linhas, gerar) {
  for (const linha of linhas) {
    if (linha[0] && !linha[2]) linha[2] = 'P-' + gerar()
  }
}

function dia(valor) {
  if (valor instanceof Date && Number.isFinite(+valor))
    return Utilities.formatDate(valor, 'America/Sao_Paulo', 'yyyy-MM-dd')
  const iso = String(valor).trim().replace(/^(\d\d)\/(\d\d)\/(\d{4})$/, '$3-$2-$1')
  const data = new Date(iso + 'T00:00:00Z')
  return /^\d{4}-\d\d-\d\d$/.test(iso) && Number.isFinite(+data) &&
    data.toISOString().startsWith(iso) ? iso : ''
}

function janela(valor) {
  const fim = dia(valor)
  exigir(fim, 'Prazo inválido.')
  const [ano, mes, n] = fim.split('-').map(Number)
  const ultimo = new Date(Date.UTC(ano, mes - 1, 0)).getUTCDate()
  const data = (m, d) => new Date(Date.UTC(ano, m, d)).toISOString().slice(0, 10)
  return {inicio: data(mes - 2, Math.min(n, ultimo)), fecha: data(mes - 1, n - 4), fim}
}

function apurar(d, instante = new Date()) {
  exigir(d.CONFIG.length === 1, 'Informe uma única edição em CONFIG.')
  const [edicao, modalidade, valor, limite, decisao, motivo] = d.CONFIG[0]
  const preco = centavos(valor)
  exigir(/^[a-z0-9-]+$/.test(edicao) && modalidade && limite && preco, 'Revise edição, modalidade, prazo e preço.')
  const prazo = janela(limite)
  const perfis = new Set()
  const pessoas = new Map()
  const auditoria = [['Origem', 'Registro', 'Revisar']]
  const contribuicoes = [['Perfil', 'Valor']]
  const participantes = [['Perfil', 'Pagamentos', 'Total']]
  const apostas = [['Concurso', 'Jogos', 'Custo']]
  const rateio = [['Perfil', 'Valor autorizado']]
  const privado = [['ID', 'Perfil', 'Previsto', 'Pago', 'A pagar']]
  const situacao = [['ID', 'Perfil', 'Situação', 'Pagamentos', 'Total']]
  const alerta = (origem, chave, msg) => auditoria.push([origem, chave, msg])
  for (const [raw, , id] of d.PARTICIPANTES) {
    const perfil = String(raw).trim().toLowerCase()
    exigir(/^@[a-z0-9_.-]+@[a-z0-9.-]+$/.test(perfil) && !perfis.has(perfil), 'Perfil inválido ou duplicado.')
    exigir(/^P-[a-zA-Z0-9-]+$/.test(id) && !pessoas.has(id), 'ID ausente ou repetido.')
    perfis.add(perfil)
    pessoas.set(id, {perfil, total: 0, n: 0, pago: 0})
  }

  const pix = new Set()
  let soma = 0, aporte = 0, pagamentos = 0, ordemAnterior = 0
  for (const [ordem, id, tx, bruto, comprovante, conciliado, aviso, , , recebido] of
       [...d.PAGAMENTOS].sort((a, b) => a[0] - b[0])) {
    exigir(Number.isSafeInteger(+ordem) && +ordem > ordemAnterior, 'Use uma ordem positiva única por transação.')
    ordemAnterior = +ordem
    const falha = msg => alerta('Pagamento', ordem, msg)
    const chave = String(tx || '').trim()
    const n = centavos(bruto)
    if (!sim(comprovante) || !sim(conciliado) || !chave || !n) {
      falha('Pendente ou inválido')
      continue
    }
    const data = dia(recebido)
    if (!data || data < prazo.inicio || data > (id === 'APORTE' ? prazo.fim : prazo.fecha)) {
      falha('Data inválida ou fora do período')
      continue
    }
    if (pix.has(chave)) {
      falha('Pix duplicado')
      continue
    }
    pix.add(chave)
    if (id === 'APORTE') {
      if (!soma || n !== (preco - (soma + aporte) % preco) % preco) {
        falha('Aporte divergente')
        continue
      }
      aporte += n
      continue
    }
    const p = pessoas.get(id)
    if (!p || (!p.n && n < preco)) {
      falha(p ? 'Inicial abaixo do mínimo' : 'ID desconhecido')
      continue
    }
    if (!sim(aviso)) falha('Enviar confirmação')
    p.total += n
    p.n++
    soma += n
    pagamentos++
    contribuicoes.push([p.perfil, n / 100])
  }
  const total = soma + aporte
  const jogos = Math.floor(total / preco)
  const residuo = total % preco
  let gastos = 0, realizados = 0
  const recibos = new Set()
  for (const [concurso, quant, custo, recibo] of d.APOSTAS) {
    const pago = centavos(custo)
    exigir(/^\d+$/.test(String(concurso)) && Number.isSafeInteger(+quant) && quant > 0 &&
      pago && recibo && !recibos.has(recibo), 'Confira concurso, quantidade, custo e comprovante único.')
    recibos.add(recibo)
    if (pago !== quant * preco) alerta('Aposta', concurso, 'Custo difere do preço dos jogos simples')
    gastos += pago
    realizados += +quant
    apostas.push([+concurso, +quant, pago / 100])
  }
  if (gastos > total || realizados > jogos) alerta('Apostas', edicao, 'Orçamento excedido')
  let premio = 0
  const premios = new Set()
  for (const [chave, bruto, recebido] of d.PREMIACOES) {
    exigir(chave && !premios.has(chave) && centavos(bruto), 'Prêmio inválido ou repetido.')
    premios.add(chave)
    if (sim(recebido)) premio += centavos(bruto)
  }
  const confirmados = [...pessoas.entries()].filter(([, p]) => p.n).sort(([a], [b]) => a.localeCompare(b))
  const qtd = confirmados.length
  exigir(['', undefined, 'PENDENTE', 'DISTRIBUIR', 'INVIAVEL'].includes(decisao), 'Decisão desconhecida.')
  const distribuir = decisao === 'DISTRIBUIR' && premio > 0
  exigir(!distribuir || qtd, 'Não há participantes confirmados.')
  exigir(decisao !== 'INVIAVEL' || String(motivo || '').trim(), 'Registre justificativa e destino.')
  const parcela = qtd ? Math.floor(premio / qtd) : 0
  const resto = premio - parcela * qtd
  for (const [id, bruto, recibo] of d.REPASSES) {
    const p = pessoas.get(id)
    exigir(distribuir && p && p.n && centavos(bruto) && recibo && !recibos.has(recibo), 'Repasse inválido ou duplicado.')
    recibos.add(recibo)
    p.pago += centavos(bruto)
  }
  let repassado = 0
  for (const [id, p] of pessoas) {
    situacao.push([id, p.perfil, p.n ? 'Confirmado' : 'Pendente', p.n, p.total / 100])
  }
  confirmados.forEach(([id, p], i) => {
    participantes.push([p.perfil, p.n, p.total / 100])
    const previsto = distribuir ? parcela + Number(i < resto) : 0
    exigir(p.pago <= previsto, 'Repasse superior ao autorizado.')
    repassado += p.pago
    privado.push([id, p.perfil, previsto / 100, p.pago / 100, (previsto - p.pago) / 100])
    if (distribuir) rateio.push([p.perfil, previsto / 100])
  })
  const resumo = [['Indicador', 'Valor'], ['Edição', edicao], ['Modalidade', modalidade],
    ['Prazo das apostas', limite], ['Preço por jogo', preco / 100], ['Participantes', qtd],
    ['Pagamentos', pagamentos], ['Contribuições', soma / 100], ['Aporte confirmado', aporte / 100],
    ['Arrecadação', total / 100], ['Jogos possíveis', jogos], ['Resíduo', residuo / 100],
    ['Aporte necessário', ((preco - residuo) % preco) / 100], ['Jogos realizados', realizados],
    ['Gastos', gastos / 100], ['Saldo', (total - gastos) / 100]]
  const resultados = [['Indicador', 'Valor'], ['Prêmio líquido recebido', premio / 100],
    ['Decisão', distribuir ? 'Distribuir' : decisao === 'INVIAVEL' ? 'Inviável' : 'Aguardando decisão'],
    ['Total repassado', repassado / 100], ['Saldo de prêmios', (premio - repassado) / 100]]
  const totais = Object.fromEntries(resumo)
  const bot = [['Indicador', 'Valor'], ['Jogos', totais['Jogos possíveis']],
    ['Arrecadação', totais.Arrecadação], ['Participantes', totais.Participantes],
    ['Edição', edicao], ['Preço em centavos', preco], ['Prazo', 'D-' + prazo.fim],
    ['Exportação UTC', instante.toISOString()]]
  return {
    interno: {RESUMO: resumo, SITUACAO: situacao, AUDITORIA: auditoria, RATEIO: privado, RESULTADOS: resultados},
    publico: {RESUMO: resumo, PARTICIPANTES: participantes, CONTRIBUICOES: contribuicoes,
      APOSTAS: apostas, RESULTADOS: resultados, RATEIO: rateio, BOT: bot}
  }
}

// Adaptador para um projeto Apps Script vinculado à administração privada.
function onOpen() {
  SpreadsheetApp.getUi().createMenu('FediBolão')
    .addItem('Vincular prestação de contas', 'vincular')
    .addItem('Preparar edição limpa', 'preparar')
    .addItem('Criar destino após restauração', 'criarDestino')
    .addItem('Recalcular administração', 'recalcular')
    .addItem('Atualizar prestação de contas', 'exportar')
    .addItem('Criar cópia privada', 'backup')
    .addItem('Ativar cópia diária', 'agendarBackup')
    .addToUi()
}

function escrever(livro, nome, dados) {
  const aba = livro.getSheetByName(nome) || livro.insertSheet(nome)
  const n = dados.length, m = dados[0].length
  const expandir = aba.getMaxRows() < n
  if (expandir) aba.insertRowsAfter(aba.getMaxRows(), n - aba.getMaxRows())
  const anterior = aba.getLastRow()
  const linhas = dados.map(l => l.map(x => typeof x === 'string' && /^\s*[=+\-]/.test(x) ? "'" + x : x))
  aba.getRange(1, 1, n, m).setValues(linhas)
  if (anterior > n) aba.getRange(n + 1, 1, anterior - n, m).clearContent()
  if (!anterior || expandir || (nome === 'BOT' && anterior < 8)) formatar(aba, nome, dados)
}

function formatar(aba, nome, dados) {
  const n = aba.getMaxRows(), m = dados[0].length
  aba.getRange(1, 1, n, m).setFontFamily('Arial').setFontSize(10)
    .setVerticalAlignment('middle').setWrap(true)
  aba.setFrozenRows(1)
  aba.setTabColor(nome === 'BOT' ? '#C77D27' : '#126860')
  aba.setColumnWidths(1, m, 190)
  aba.setColumnWidth(1, 260)
  aba.setRowHeight(1, 36)
  aba.getRange(1, 1, 1, m).setBackground('#13334A').setFontColor('#FFFFFF').setFontWeight('bold')
  if (n > 1 && !(nome in ENTRADAS)) {
    aba.getRange(2, 1, n - 1, m).setBackground('#F0F7F6').setFontColor('#173951')
    const dinheiro = '"R$" #,##0.00'
    dados[0].forEach((h, i) => {
      if (['Valor autorizado', 'Total', 'Custo', 'Previsto', 'Pago', 'A pagar'].includes(h) ||
          (nome === 'CONTRIBUICOES' && h === 'Valor')) {
        aba.getRange(2, i + 1, n - 1, 1).setNumberFormat(dinheiro)
      }
    })
    if (nome === 'RESUMO' || nome === 'RESULTADOS') {
      const indices = nome === 'RESUMO' ? [5, 8, 9, 10, 12, 13, 15, 16] : [2, 4, 5]
      indices.forEach(i => aba.getRange(i, 2).setNumberFormat(dinheiro))
      aba.setColumnWidth(2, 300)
    }
    if (nome === 'BOT') {
      aba.getRange('B3').setNumberFormat('0.00')
      aba.getRange('B6').setNumberFormat('0')
      aba.getRange('B7:B8').setNumberFormat('@')
    }
  }
}

function privado() {
  const livro = SpreadsheetApp.getActiveSpreadsheet()
  const arquivo = DriveApp.getFileById(livro.getId())
  exigir(arquivo.getSharingAccess() === DriveApp.Access.PRIVATE, 'Remova o acesso público da administração.')
  return livro
}

function preparar() {
  const livro = privado()
  exigir(livro.getSheets().length === 1 && !livro.getSheets()[0].getLastRow(), 'Comece com um arquivo vazio.')
  livro.getSheets()[0].setName('CONFIG')
  livro.setSpreadsheetLocale('pt_BR')
  livro.setSpreadsheetTimeZone('America/Sao_Paulo')
  for (const [nome, cabecalho] of Object.entries(ENTRADAS)) {
    escrever(livro, nome, [cabecalho])
    const aba = livro.getSheetByName(nome)
    aba.getRange(2, 1, aba.getMaxRows() - 1, cabecalho.length).setFontColor('#174DA2')
    if (nome === 'PAGAMENTOS') {
      aba.getRange('C2:C').setNumberFormat('@')
      aba.getRange('E2:G').setDataValidation(SpreadsheetApp.newDataValidation()
        .requireValueInList(['sim', 'não']).setAllowInvalid(false).build())
    }
    if (nome === 'CONFIG') {
      aba.getRange('E2').setDataValidation(SpreadsheetApp.newDataValidation()
        .requireValueInList(['PENDENTE', 'DISTRIBUIR', 'INVIAVEL']).setAllowInvalid(false).build())
    }
  }
  criarDestino()
}

function criarDestino() {
  privado()
  const props = PropertiesService.getDocumentProperties()
  exigir(!props.getProperty('destino'), 'Esta edição já possui destino.')
  const destino = SpreadsheetApp.create('FediBolão — Prestação de contas')
  destino.getSheets()[0].setName('RESUMO')
  destino.setSpreadsheetLocale('pt_BR')
  destino.setSpreadsheetTimeZone('America/Sao_Paulo')
  PropertiesService.getDocumentProperties().setProperty('destino', destino.getId())
  SpreadsheetApp.getUi().alert('Arquivo de prestação de contas ainda restrito. Confira antes de compartilhar: ' + destino.getUrl())
}

function lerEntradas(livro) {
  const d = {}
  for (const [nome, campos] of Object.entries(ENTRADAS)) {
    const aba = livro.getSheetByName(nome)
    const [titulos, ...linhas] = aba.getDataRange().getValues()
    exigir(JSON.stringify(titulos) === JSON.stringify(campos), 'Confira as colunas de ' + nome)
    if (nome === 'PARTICIPANTES' && linhas.some(l => l[0] && !l[2])) {
      identificar(linhas, () => Utilities.getUuid())
      aba.getRange(2, 3, linhas.length, 1).setValues(linhas.map(l => [l[2]]))
    }
    d[nome] = linhas.filter(l => l.some(x => x !== '' && x !== false))
  }
  return d
}

// A aba privada é copiada junto com o backup. Nunca faz parte da exportação.
function selos(d, resultado, hoje, anteriores, confirmar) {
  const [edicao, , preco, limite, decisao, motivo] = d.CONFIG[0]
  const encerrado = hoje > janela(limite).fecha
  const ids = resultado.interno.RATEIO.slice(1).map(([id, perfil]) => [id, perfil])
  const participantes = JSON.stringify([edicao, centavos(preco), dia(limite), ids])
  const divisao = JSON.stringify([decisao, motivo, resultado.publico.RESULTADOS[1], resultado.publico.RATEIO])
  const aprovado = ['DISTRIBUIR', 'INVIAVEL'].includes(decisao)
  exigir(!aprovado || (encerrado && resultado.publico.RESULTADOS[1][1] > 0), 'Confira o encerramento e o prêmio.')
  if (!encerrado && !anteriores.some(Boolean)) return anteriores
  const novos = [participantes, divisao].map((texto, i) => {
    const hash = Utilities.base64EncodeWebSafe(Utilities.computeDigest(Utilities.DigestAlgorithm.SHA_256, texto))
    exigir(!anteriores[i] || anteriores[i] === hash, i ? 'Rateio aprovado alterado.' : 'Lista encerrada alterada.')
    if (!anteriores[i] && (i ? aprovado : encerrado)) {
      exigir(confirmar, 'Confira os dados e use Recalcular administração para confirmar o fechamento ou rateio.')
      return hash
    }
    return anteriores[i] || ''
  })
  return novos
}

function processar(livro, confirmar) {
  exigir(livro.getSpreadsheetTimeZone() === 'America/Sao_Paulo', 'Ajuste o fuso para São Paulo.')
  const entradas = lerEntradas(livro)
  const agora = new Date()
  const resultado = apurar(entradas, agora)
  const controle = livro.getSheetByName('_CONTROLE')
  const antigos = controle ? controle.getRange('A1:B1').getValues()[0] : ['', '']
  const novos = selos(entradas, resultado, dia(agora), antigos, confirmar)
  if (novos.some((v, i) => v !== antigos[i])) {
    const aba = controle || livro.insertSheet('_CONTROLE')
    aba.getRange('A1:B1').setValues([novos])
    aba.hideSheet()
  }
  for (const [nome, linhas] of Object.entries(resultado.interno)) escrever(livro, nome, linhas)
  return resultado
}

function atualizar(publicar) {
  const lock = LockService.getDocumentLock()
  lock.waitLock(15000)
  try {
    const livro = privado()
    const resultado = processar(livro, !publicar)
    if (publicar) {
      const id = PropertiesService.getDocumentProperties().getProperty('destino')
      exigir(id && id !== livro.getId(), 'Confira o destino.')
      const destino = SpreadsheetApp.openById(id)
      exigir(destino.getSheets().every(a => Object.hasOwnProperty.call(resultado.publico, a.getName())),
        'Há abas desconhecidas no destino.')
      for (const [nome, linhas] of Object.entries(resultado.publico)) escrever(destino, nome, linhas)
    }
    SpreadsheetApp.flush()
  } finally {
    lock.releaseLock()
  }
}

function recalcular() {
  const livro = privado()
  const config = livro.getSheetByName('CONFIG').getRange('D2:E2').getValues()[0]
  if (dia(new Date()) > janela(config[0]).fecha) {
    const ui = SpreadsheetApp.getUi()
    const aviso = 'Ao recalcular após o prazo, a lista de confirmados fica fixa. ' +
      'Uma decisão final também fixa o rateio. Já conferiu os pagamentos e a decisão?'
    if (ui.alert(aviso, ui.ButtonSet.YES_NO) !== ui.Button.YES) return
  }
  atualizar(false)
}

function exportar() {
  const ui = SpreadsheetApp.getUi()
  if (ui.alert('Atualizar o arquivo de prestação com perfis e valores?', ui.ButtonSet.YES_NO) === ui.Button.YES) {
    atualizar(true)
  }
}

function onEdit(e) {
  if (!e || !(e.range.getSheet().getName() in ENTRADAS)) return
  const nome = e.range.getSheet().getName()
  if (e.range.getNumColumns() === 1 &&
      ((nome === 'PARTICIPANTES' && e.range.getColumn() === 2) ||
       (nome === 'PAGAMENTOS' && [8, 9].includes(e.range.getColumn())))) return
  // Gatilho simples não usa Drive nem acessa o arquivo público.
  const lock = LockService.getDocumentLock()
  if (!lock.tryLock(3000)) return
  try {
    processar(e.source, false)
    SpreadsheetApp.flush()
  } catch (erro) {
    e.source.toast('Revise as entradas e recalcule. Os totais anteriores podem estar desatualizados.')
  } finally {
    lock.releaseLock()
  }
}

function backup() {
  const livro = privado()
  const props = PropertiesService.getDocumentProperties()
  const id = props.getProperty('pasta')
  const pasta = id ? DriveApp.getFolderById(id) : DriveApp.createFolder('FediBolão — backups ' + livro.getId())
  exigir(pasta.getSharingAccess() === DriveApp.Access.PRIVATE && !pasta.getEditors().length &&
    !pasta.getViewers().length, 'Use uma pasta exclusiva do proprietário.')
  props.setProperty('pasta', pasta.getId())
  const prefixo = 'copia-' + livro.getId() + '-'
  DriveApp.getFileById(livro.getId()).makeCopy(prefixo + new Date().toISOString(), pasta)
  const arquivos = pasta.getFiles()
  while (arquivos.hasNext()) {
    const arq = arquivos.next()
    if (arq.getName().startsWith(prefixo) && Date.now() - arq.getDateCreated().getTime() > 30 * 86400000) {
      arq.setTrashed(true)
    }
  }
}

function agendarBackup() {
  backup()
  if (!ScriptApp.getProjectTriggers().some(t => t.getHandlerFunction() === 'backup')) {
    ScriptApp.newTrigger('backup').timeBased().everyDays(1).atHour(3).inTimezone('America/Sao_Paulo').create()
  }
}

if (typeof module !== 'undefined') module.exports = {apurar, identificar, ENTRADAS, backup, janela, selos}


function vincular() {
  const ui = SpreadsheetApp.getUi()
  const admin = privado()
  const pergunta = ui.prompt('Cole o link do arquivo de prestação de contas importado.')
  if (pergunta.getSelectedButton() !== ui.Button.OK) return
  const id = pergunta.getResponseText().match(/spreadsheets\/d\/([A-Za-z0-9_-]+)/)
  exigir(id && id[1] !== admin.getId(), 'Confira a URL.')
  const destino = SpreadsheetApp.openById(id[1])
  exigir(admin.getSpreadsheetTimeZone() === 'America/Sao_Paulo',
    'Ajuste o fuso da administração para São Paulo em Arquivo → Configurações.')
  const abas = Object.keys(apurar(lerEntradas(admin)).publico)
  exigir(destino.getSheets().length === abas.length && abas.every(a => destino.getSheetByName(a)), 'Confira as abas de destino.')
  if (ui.alert('Vincular a ' + destino.getName() + '?', ui.ButtonSet.YES_NO) !== ui.Button.YES) return
  PropertiesService.getDocumentProperties().setProperty('destino', id[1])
  ui.alert('Destino vinculado. Confira os dados antes de recalcular.')
}
