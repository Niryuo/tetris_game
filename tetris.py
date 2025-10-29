import pygame 
import random
import math
import sys

pygame.init()
pygame.font.init()
DISPLAY_WIDTH = 1200
DISPLAY_HEIGHT = 800
gameDisplay = pygame.display.set_mode((DISPLAY_WIDTH,DISPLAY_HEIGHT))
pygame.display.set_caption('Tetris')
clock = pygame.time.Clock()
pieceNames = ('I', 'O', 'T', 'S', 'Z', 'J', 'L')


STARTING_LEVEL = 0 #Старовый лвл
MOVE_PERIOD_INIT = 5 #Скорость перемещения детали при нажатии клавиш со стрелками вверх/вправо/влево
CLEAR_ANI_PERIOD = 3 #Скорость анимации очищения линии
SINE_ANI_PERIOD = 100 #Скорость эффекта мигания
SB_FONT_SIZE = 29 
FONT_SIZE_SMALL = 17 
PAUSE_FONT_SIZE = 66
GAMEOVER_FONT_SIZE = 66
TITLE_FONT_SIZE = 70
VERSION_FONT_SIZE = 20

fontSB = pygame.font.SysFont('agencyfb', SB_FONT_SIZE)
fontSmall = pygame.font.SysFont('agencyfb', FONT_SIZE_SMALL)
fontPAUSE = pygame.font.SysFont('agencyfb', PAUSE_FONT_SIZE)
fontGAMEOVER = pygame.font.SysFont('agencyfb', GAMEOVER_FONT_SIZE)
fontTitle = pygame.font.SysFont('agencyfb', TITLE_FONT_SIZE)
fontVersion = pygame.font.SysFont('agencyfb', VERSION_FONT_SIZE)

ROW = (0)
COL = (1)


BLACK = (0,0,0)
WHITE = (255,255,255)
DARK_GRAY = (80,80,80)
Yellow = (255,216,0)
LIGHT_GRAY = (150,150,150)
BORDER_COLOR = Yellow
NUM_COLOR = WHITE
TEXT_COLOR = Yellow


# цвета
blockColors = {
'I' : (19,232,232), 
'O' : (236,236,14),
'T' : (126,5,126), 
'S' : (0,128,0), 
'Z' : (236,14,14), 
'J' : (30,30,201), 
'L' : (240,110,2) } 

#Initial определения блоков для каждой части
pieceDefs = {
'I' : ((1,0),(1,1),(1,2),(1,3)),
'O' : ((0,1),(0,2),(1,1),(1,2)),
'T' : ((0,1),(1,0),(1,1),(1,2)),
'S' : ((0,1),(0,2),(1,0),(1,1)),
'Z' : ((0,0),(0,1),(1,1),(1,2)),
'J' : ((0,0),(1,0),(1,1),(1,2)),
'L' : ((0,2),(1,0),(1,1),(1,2)) }

directions = {
'down' : (1,0),
'right' : (0,1),
'left' : (0,-1),
'downRight' : (1,1),
'downLeft' : (1,-1),
'noMove' : (0,0) }

levelSpeeds = (48,43,38,33,28,23,18,13,8,6,5,5,5,4,4,4,3,3,3,2,2,2,2,2,2,2,2,2,2)

baseLinePoints = (0,40,100,300,1200)
## Общий счет рассчитывается следующим образом: Score = level*baseLinePoints[clearedLineNumberAtATime] + totalDropCount
#Сброс означает действие, при котором игрок принудительно опускает фигуру вниз вместо падения(Комбинация: вниз, вниз-влево, вниз-вправо)

#Class для клавиш ввода и проверки их состояния
class GameKeyInput:
	
	def __init__(self):
		self.xNav = self.KeyName('idle',False) # 'left' 'right'
		self.down = self.KeyName('idle',False) # 'pressed' 'released'
		self.rotate = self.KeyName('idle',False) # 'pressed' //KEY UP
		self.cRotate = self.KeyName('idle',False) # 'pressed' //KEY Z
		self.enter = self.KeyName('idle',False) # 'pressed' //KEY Enter
		self.pause = self.KeyName('idle',False) # 'pressed' //KEY P
		self.restart = self.KeyName('idle',False) # 'pressed' //KEY R
	
	class KeyName:
	
		def __init__(self,initStatus,initTrig):
			self.status = initStatus
			self.trig = initTrig
				

#Клас для слежки нажатия кнопок
class GameClock:
	
	def __init__(self):
		self.frameTick = 32 
		self.pausedMoment = 0
		self.move = self.TimingType(MOVE_PERIOD_INIT) 
		self.fall = self.TimingType(levelSpeeds[STARTING_LEVEL]) #Падение обьектов
		self.clearAniStart = 0
	
	class TimingType:
		
		def __init__(self,framePeriod):
			self.preFrame = 0
			self.framePeriod = framePeriod
			
		def check(self,frameTick):
			if frameTick - self.preFrame > self.framePeriod - 1:
				self.preFrame = frameTick
				return True
			return False
	
	def pause(self):
		self.pausedMoment = self.frameTick
	
	def unpause(self):
		self.frameTick = self.pausedMoment
	
	def restart(self):
		self.frameTick = 0
		self.pausedMoment = 0
		self.move = self.TimingType(MOVE_PERIOD_INIT)
		self.fall = self.TimingType(levelSpeeds[STARTING_LEVEL])
		self.clearAniStart = 0
		
	def update(self):
		self.frameTick = self.frameTick + 1
		

# Класс всех механик, визуалок и евентов клавиш
class MainBoard:

	def __init__(self,blockSize,xPos,yPos,colNumber,rowNumber,boardLineWidth,blockLineWidth,scoreBoardWidth):
		
		#Размеры и позиции инициализации
		self.blockSize = blockSize
		self.xPos = xPos
		self.yPos = yPos
		self.colNumber = colNumber
		self.rowNumber = rowNumber
		self.boardLineWidth = boardLineWidth
		self.blockLineWidth = blockLineWidth
		self.scoreBoardWidth = scoreBoardWidth
		
		#Матрица, содержащая все существующие на игровом поле блоки, кроме движущейся фигуры
		self.blockMath = [['empty'] * colNumber for i in range(rowNumber)]
		
		self.piece = MovingPiece(colNumber,rowNumber,'uncreated')
		
		self.lineClearStatus = 'idle' # 'clearRunning' 'clearFin'
		self.clearedLines = [-1,-1,-1,-1]
		
		self.gameStatus = 'firstStart' # 'gameOver'
		self.gamePause = False
		self.nextPieces = ['I','I']
		
		self.score = 0
		self.level = STARTING_LEVEL
		self.lines = 0
	
	def restart(self):
		self.blockMath = [['empty'] * self.colNumber for i in range(self.rowNumber)]
		
		self.piece = MovingPiece(self.colNumber,self.rowNumber,'uncreated')
		
		self.lineClearStatus = 'idle'
		self.clearedLines = [-1,-1,-1,-1]		
		gameClock.fall.preFrame = gameClock.frameTick
		self.generateNextTwoPieces()
		self.gameStatus = 'running'
		self.gamePause = False
		
		self.score = 0
		self.level = STARTING_LEVEL
		self.lines = 0
		
		gameClock.restart()
		
	
	def erase_BLOCK(self,xRef,yRef,row,col):
		pygame.draw.rect(gameDisplay, BLACK, [xRef+(col*self.blockSize),yRef+(row*self.blockSize),self.blockSize,self.blockSize],0)
		
	
	def draw_BLOCK(self,xRef,yRef,row,col,color):
		pygame.draw.rect(gameDisplay, BLACK, [xRef+(col*self.blockSize),yRef+(row*self.blockSize),self.blockSize,self.blockLineWidth],0)
		pygame.draw.rect(gameDisplay, BLACK, [xRef+(col*self.blockSize)+self.blockSize-self.blockLineWidth,yRef+(row*self.blockSize),self.blockLineWidth,self.blockSize],0)
		pygame.draw.rect(gameDisplay, BLACK, [xRef+(col*self.blockSize),yRef+(row*self.blockSize),self.blockLineWidth,self.blockSize],0)
		pygame.draw.rect(gameDisplay, BLACK, [xRef+(col*self.blockSize),yRef+(row*self.blockSize)+self.blockSize-self.blockLineWidth,self.blockSize,self.blockLineWidth],0)

		pygame.draw.rect(gameDisplay, color, [xRef+(col*self.blockSize)+self.blockLineWidth,yRef+(row*self.blockSize)+self.blockLineWidth,self.blockSize-(2*self.blockLineWidth),self.blockSize-(2*self.blockLineWidth)],0)

	def draw_GAMEBOARD_BORDER(self):
		pygame.draw.rect(gameDisplay, BORDER_COLOR, [self.xPos-self.boardLineWidth-self.blockLineWidth,self.yPos-self.boardLineWidth-self.blockLineWidth,(self.blockSize*self.colNumber),self.boardLineWidth],1)
		pygame.draw.rect(gameDisplay, BORDER_COLOR, [self.xPos+(self.blockSize*self.colNumber)+self.blockLineWidth,self.yPos-self.boardLineWidth-self.blockLineWidth,self.boardLineWidth,(self.blockSize*self.rowNumber)+(2*self.boardLineWidth)+(2*self.blockLineWidth)],1)
		pygame.draw.rect(gameDisplay, BORDER_COLOR, [self.xPos-self.boardLineWidth-self.blockLineWidth,self.yPos-self.boardLineWidth-self.blockLineWidth,self.boardLineWidth,(self.blockSize*self.rowNumber)+(2*self.blockLineWidth)],1)
		pygame.draw.rect(gameDisplay, BORDER_COLOR, [self.xPos-self.boardLineWidth-self.blockLineWidth,self.yPos+(self.blockSize*self.rowNumber)+self.blockLineWidth,(self.blockSize*self.colNumber)+(2*self.boardLineWidth)+(2*self.blockLineWidth),self.boardLineWidth],1)
	
	def draw_GAMEBOARD_CONTENT(self):
	
		if self.gameStatus == 'firstStart':	
			
			titleText = fontTitle.render('TETRIS', False, WHITE)
			gameDisplay.blit(titleText,(self.xPos+1.55*self.blockSize,self.yPos+4*self.blockSize))
			
			
		else:
		
			for row in range(0,self.rowNumber):
				for col in range(0,self.colNumber):
					if self.blockMath[row][col] == 'empty':
						self.erase_BLOCK(self.xPos,self.yPos,row,col)
					else:
						self.draw_BLOCK(self.xPos,self.yPos,row,col,blockColors[self.blockMath[row][col]])
						
			if self.piece.status == 'moving':
				for i in range(0,4):
					self.draw_BLOCK(self.xPos,self.yPos,self.piece.blocks[i].currentPosition.row, self.piece.blocks[i].currentPosition.col, blockColors[self.piece.type])
					
			if self.gamePause == True:
				pygame.draw.rect(gameDisplay, DARK_GRAY, [self.xPos+1*self.blockSize,self.yPos+8*self.blockSize,8*self.blockSize,4*self.blockSize],0)
				pauseText = fontPAUSE.render('PAUSE', False, BLACK)
				gameDisplay.blit(pauseText,(self.xPos+1.65*self.blockSize,self.yPos+8*self.blockSize))
			
			if self.gameStatus == 'gameOver':
				pygame.draw.rect(gameDisplay, LIGHT_GRAY, [self.xPos+1*self.blockSize,self.yPos+8*self.blockSize,8*self.blockSize,8*self.blockSize],0)
				gameOverText0 = fontGAMEOVER.render('GAME', False, BLACK)
				gameDisplay.blit(gameOverText0,(self.xPos+2.2*self.blockSize,self.yPos+8*self.blockSize))
				gameOverText1 = fontGAMEOVER.render('OVER', False, BLACK)
				gameDisplay.blit(gameOverText1,(self.xPos+2.35*self.blockSize,self.yPos+12*self.blockSize))
		
		
	def draw_SCOREBOARD_BORDER(self):
		pygame.draw.rect(gameDisplay, BORDER_COLOR, [self.xPos+(self.blockSize*self.colNumber)+self.blockLineWidth,self.yPos-self.boardLineWidth-self.blockLineWidth,self.scoreBoardWidth+self.boardLineWidth,self.boardLineWidth],0)
		pygame.draw.rect(gameDisplay, BORDER_COLOR, [self.xPos+(self.blockSize*self.colNumber)+self.boardLineWidth+self.blockLineWidth+self.scoreBoardWidth,self.yPos-self.boardLineWidth-self.blockLineWidth,self.boardLineWidth,(self.blockSize*self.rowNumber)+(2*self.boardLineWidth)+(2*self.blockLineWidth)],0)
		pygame.draw.rect(gameDisplay, BORDER_COLOR, [self.xPos+(self.blockSize*self.colNumber)+self.blockLineWidth,self.yPos+(self.blockSize*self.rowNumber)+self.blockLineWidth,self.scoreBoardWidth+self.boardLineWidth,self.boardLineWidth],0)
	
	def draw_SCOREBOARD_CONTENT(self):
		
		xPosRef = self.xPos+(self.blockSize*self.colNumber)+self.boardLineWidth+self.blockLineWidth
		yPosRef = self.yPos
		yLastBlock = self.yPos+(self.blockSize*self.rowNumber)
	
		if self.gameStatus == 'running':
			nextPieceText = fontSB.render('Next:', False, TEXT_COLOR)
			gameDisplay.blit(nextPieceText,(xPosRef+self.blockSize+1.55,self.yPos))
			
			blocks = [[0,0],[0,0],[0,0],[0,0]]
			origin = [0,0]
			for i in range(0,4):
				blocks[i][ROW] = origin[ROW] + pieceDefs[self.nextPieces[1]][i][ROW]
				blocks[i][COL] = origin[COL] + pieceDefs[self.nextPieces[1]][i][COL]
				
				if self.nextPieces[1] == 'O':
					self.draw_BLOCK(xPosRef+0.5*self.blockSize,yPosRef+2.25*self.blockSize,blocks[i][ROW],blocks[i][COL],blockColors[self.nextPieces[1]])
				elif self.nextPieces[1] == 'I':
					self.draw_BLOCK(xPosRef+0.5*self.blockSize,yPosRef+1.65*self.blockSize,blocks[i][ROW],blocks[i][COL],blockColors[self.nextPieces[1]])
				else:
					self.draw_BLOCK(xPosRef+1*self.blockSize,yPosRef+2.25*self.blockSize,blocks[i][ROW],blocks[i][COL],blockColors[self.nextPieces[1]])
			
			restartText = fontSmall.render('R - Restart', False, WHITE)
			gameDisplay.blit(restartText,(xPosRef+1*self.blockSize,yLastBlock-14*self.blockSize))

			if self.gamePause == False:
				pauseText = fontSmall.render('P - Pause', False, WHITE)
				gameDisplay.blit(pauseText,(xPosRef+1*self.blockSize,yLastBlock-15*self.blockSize))
			else:
				unpauseText = fontSmall.render('P - Unpause', False, self.whiteSineAnimation())
				gameDisplay.blit(unpauseText,(xPosRef+1*self.blockSize,yLastBlock-15*self.blockSize))
				
					
		else:
		
			yBlockRef = 0.3
			text0 = fontSB.render('press', False, self.whiteSineAnimation())
			gameDisplay.blit(text0,(xPosRef+self.blockSize,self.yPos+yBlockRef*self.blockSize))
			text1 = fontSB.render('enter', False, self.whiteSineAnimation())
			gameDisplay.blit(text1,(xPosRef+self.blockSize,self.yPos+(yBlockRef+1.5)*self.blockSize))
			text2 = fontSB.render('to', False, self.whiteSineAnimation())
			gameDisplay.blit(text2,(xPosRef+self.blockSize,self.yPos+(yBlockRef+3)*self.blockSize))
			if self.gameStatus == 'firstStart':
				text3 = fontSB.render('start', False, self.whiteSineAnimation())
				gameDisplay.blit(text3,(xPosRef+self.blockSize,self.yPos+(yBlockRef+4.5)*self.blockSize))
			else:
				text3 = fontSB.render('restart', False, self.whiteSineAnimation())
				gameDisplay.blit(text3,(xPosRef+self.blockSize,self.yPos+(yBlockRef+4.5)*self.blockSize))		
		
		pygame.draw.rect(gameDisplay, BORDER_COLOR, [xPosRef,yLastBlock-12.5*self.blockSize,self.scoreBoardWidth,self.boardLineWidth],1)
		
		scoreText = fontSB.render('score:', False, TEXT_COLOR)
		gameDisplay.blit(scoreText,(xPosRef+self.blockSize,yLastBlock-12*self.blockSize))
		scoreNumText = fontSB.render(str(self.score), False, NUM_COLOR)
		gameDisplay.blit(scoreNumText,(xPosRef+self.blockSize,yLastBlock-10*self.blockSize))
		
		levelText = fontSB.render('level:', False, TEXT_COLOR)
		gameDisplay.blit(levelText,(xPosRef+self.blockSize,yLastBlock-8*self.blockSize))
		levelNumText = fontSB.render(str(self.level), False, NUM_COLOR)
		gameDisplay.blit(levelNumText,(xPosRef+self.blockSize,yLastBlock-6*self.blockSize))
		
		linesText = fontSB.render('lines:', False, TEXT_COLOR)
		gameDisplay.blit(linesText,(xPosRef+self.blockSize,yLastBlock-4*self.blockSize))
		linesNumText = fontSB.render(str(self.lines), False, NUM_COLOR)
		gameDisplay.blit(linesNumText,(xPosRef+self.blockSize,yLastBlock-2*self.blockSize))
	
	# Все рисунки на экране происходят в этой функции, вызываемой на каждой итерации цикла игры
	def draw(self):
		
		self.draw_GAMEBOARD_BORDER()
		self.draw_SCOREBOARD_BORDER()
		
		self.draw_GAMEBOARD_CONTENT()
		self.draw_SCOREBOARD_CONTENT()
		
	def whiteSineAnimation(self):
		
		sine = math.floor(255 * math.fabs(math.sin(2*math.pi*(gameClock.frameTick/(SINE_ANI_PERIOD*2)))))
		sineEffect = [sine,sine,sine]
		return sineEffect
	
	def lineClearAnimation(self):
	
		clearAniStage = math.floor((gameClock.frameTick - gameClock.clearAniStart)/CLEAR_ANI_PERIOD)
		halfCol = math.floor(self.colNumber/2)
		if clearAniStage < halfCol:
			for i in range(0,4):
				if self.clearedLines[i] >= 0:
					self.blockMath[self.clearedLines[i]][(halfCol)+clearAniStage] = 'empty'
					self.blockMath[self.clearedLines[i]][(halfCol-1)-clearAniStage] = 'empty'
		else:
			self.lineClearStatus = 'cleared'
	
	def dropFreeBlocks(self):
		
		for cLIndex in range(0,4):
			if self.clearedLines[cLIndex] >= 0:
				for rowIndex in range(self.clearedLines[cLIndex],0,-1):
					for colIndex in range(0,self.colNumber):
						self.blockMath[rowIndex+cLIndex][colIndex] = self.blockMath[rowIndex+cLIndex-1][colIndex]
				
				for colIndex in range(0,self.colNumber):
					self.blockMath[0][colIndex] = 'empty'
	
	def getCompleteLines(self): 
		
		clearedLines = [-1,-1,-1,-1]
		cLIndex = -1
		rowIndex = self.rowNumber - 1
		
		while rowIndex >= 0:
			for colIndex in range(0,self.colNumber):
				if self.blockMath[rowIndex][colIndex] == 'empty':
					rowIndex = rowIndex - 1
					break
				if colIndex == self.colNumber - 1:
					cLIndex = cLIndex + 1
					clearedLines[cLIndex] = rowIndex
					rowIndex = rowIndex - 1

		if cLIndex >= 0:
			gameClock.clearAniStart = gameClock.frameTick
			self.lineClearStatus = 'clearRunning'
		else:
			self.prepareNextSpawn()
			
		return clearedLines
	
	def prepareNextSpawn(self):
		self.generateNextPiece()
		self.lineClearStatus = 'idle'
		self.piece.status = 'uncreated'
	
	def generateNextTwoPieces(self):
		self.nextPieces[0] = pieceNames[random.randint(0,6)]
		self.nextPieces[1] = pieceNames[random.randint(0,6)]
		self.piece.type = self.nextPieces[0]
		
	def generateNextPiece(self):
		self.nextPieces[0] = self.nextPieces[1]
		self.nextPieces[1] = pieceNames[random.randint(0,6)]
		self.piece.type = self.nextPieces[0]
		
	def checkAndApplyGameOver(self):
		if self.piece.gameOverCondition == True:
			self.gameStatus = 'gameOver'
			for i in range(0,4):
				if self.piece.blocks[i].currentPosition.row >= 0 and self.piece.blocks[i].currentPosition.col >= 0:
					self.blockMath[self.piece.blocks[i].currentPosition.row][self.piece.blocks[i].currentPosition.col] = self.piece.type
	
	def updateScores(self):
		
		clearedLinesNumber = 0
		for i in range(0,4):
			if self.clearedLines[i] > -1:
				clearedLinesNumber = clearedLinesNumber + 1
				
		self.score = self.score + (self.level+1)*baseLinePoints[clearedLinesNumber] + self.piece.dropScore
		if self.score > 999999:
			self.score = 999999
		self.lines = self.lines + clearedLinesNumber
		self.level = STARTING_LEVEL + math.floor(self.lines/10)
		if self.level > 99:
			self.level = 99
	
	def updateSpeed(self):
	
		if self.level < 29:
			gameClock.fall.framePeriod = levelSpeeds[self.level]
		else:
			gameClock.fall.framePeriod = 1
			
		if gameClock.fall.framePeriod < 4:
			gameClock.fall.framePeriod = gameClock.move.framePeriod
	
	# Все игровые события и механики помещены в эту функцию, вызываемую на каждой итерации цикла игры
	def gameAction(self):
		
		if self.gameStatus == 'firstStart':
			if key.enter.status == 'pressed':
				self.restart()
		
		elif self.gameStatus == 'running':
			
			if key.restart.trig == True:
				self.restart()
				key.restart.trig = False
			
			if self.gamePause == False:
			
				self.piece.move(self.blockMath)
				self.checkAndApplyGameOver()
				
				if key.pause.trig == True:
					gameClock.pause()
					self.gamePause = True
					key.pause.trig = False
				
				if self.gameStatus != 'gameOver':
					if self.piece.status == 'moving':
						if key.rotate.trig == True:	
							self.piece.rotate('CW')
							key.rotate.trig = False
							
						if key.cRotate.trig == True:	
							self.piece.rotate('cCW')
							key.cRotate.trig = False
							
					elif self.piece.status == 'collided':			
						if self.lineClearStatus == 'idle':
							for i in range(0,4):
								self.blockMath[self.piece.blocks[i].currentPosition.row][self.piece.blocks[i].currentPosition.col] = self.piece.type
							self.clearedLines = self.getCompleteLines()
							self.updateScores()
							self.updateSpeed()
						elif self.lineClearStatus == 'clearRunning':
							self.lineClearAnimation()
						else: # 'clearFin'
							self.dropFreeBlocks()					
							self.prepareNextSpawn()
			
			else:
				if key.pause.trig == True:
					gameClock.unpause()
					self.gamePause = False
					key.pause.trig = False
		
		else:
			if key.enter.status == 'pressed':
				self.restart()
				
class MovingPiece:

	def __init__(self,colNumber,rowNumber,status):

		self.colNumber = colNumber
		self.rowNumber = rowNumber

		self.blockMath = [['empty'] * colNumber for i in range(rowNumber)]
		
		self.blocks = []
		for i in range(0,4):
			self.blocks.append(MovingBlock())
		
		self.currentDef = [[0] * 2 for i in range(4)]
		self.status = status # 'uncreated' 'moving' 'collided'
		self.type = 'I' # 'O', 'T', 'S', 'Z', 'J', 'L'
		
		self.gameOverCondition = False
		
		self.dropScore = 0
		self.lastMoveType = 'noMove'
	
	def applyNextMove(self):
		for i in range(0,4):
			self.blocks[i].currentPosition.col = self.blocks[i].nextPosition.col
			self.blocks[i].currentPosition.row = self.blocks[i].nextPosition.row
	
	def applyFastMove(self):
		
		if gameClock.move.check(gameClock.frameTick) == True:
			if self.lastMoveType == 'downRight' or self.lastMoveType == 'downLeft' or self.lastMoveType == 'down':
				self.dropScore = self.dropScore + 1
			self.applyNextMove()
			
	def slowMoveAction(self):
	
		if gameClock.fall.check(gameClock.frameTick) == True:
			if self.movCollisionCheck('down') == True:
				self.createNextMove('noMove')
				self.status = 'collided'
			else:
				self.createNextMove('down')
				self.applyNextMove()		
			
	def createNextMove(self,moveType):
		
		self.lastMoveType = moveType
		
		for i in range(0,4):
			self.blocks[i].nextPosition.row = self.blocks[i].currentPosition.row + directions[moveType][ROW]
			self.blocks[i].nextPosition.col = self.blocks[i].currentPosition.col + directions[moveType][COL]
			
	def movCollisionCheck_BLOCK(self,dirType,blockIndex):
		if dirType == 'down':
			if (self.blocks[blockIndex].currentPosition.row+1 > self.rowNumber-1) or self.blockMath[self.blocks[blockIndex].currentPosition.row+directions[dirType][ROW]][self.blocks[blockIndex].currentPosition.col+directions[dirType][COL]] != 'empty':
				return True
		else:
			if ( ((directions[dirType][COL])*(self.blocks[blockIndex].currentPosition.col+directions[dirType][COL])) > ( ((self.colNumber-1)+(directions[dirType][COL])*(self.colNumber-1)) / 2 ) or 
				   self.blockMath[self.blocks[blockIndex].currentPosition.row+directions[dirType][ROW]][self.blocks[blockIndex].currentPosition.col+directions[dirType][COL]] != 'empty' ):
				return True
		return False	
			
	def movCollisionCheck(self,dirType): #Collision check for next move
		for i in range(0,4):
			if self.movCollisionCheck_BLOCK(dirType,i) == True:
				return True
		return False
		
	def rotCollisionCheck_BLOCK(self,blockCoor):
		if ( blockCoor[ROW]>self.rowNumber-1 or blockCoor[ROW]<0 or blockCoor[COL]>self.colNumber-1 or blockCoor[COL]<0 or self.blockMath[blockCoor[ROW]][blockCoor[COL]] != 'empty'):
			return True
		return False
		
	def rotCollisionCheck(self,blockCoorList): #Коллизия проверяющая поворот
		for i in range(0,4):
			if self.rotCollisionCheck_BLOCK(blockCoorList[i]) == True:
				return True
		return False
		
	def spawnCollisionCheck(self,origin): #Коллизия проверяющая на спавн сущностей
		for i in range(0,4):
			spawnRow = origin[ROW] + pieceDefs[self.type][i][ROW]			
			spawnCol = origin[COL] + pieceDefs[self.type][i][COL]
			if spawnRow >= 0 and spawnCol >= 0:
				if self.blockMath[spawnRow][spawnCol] != 'empty':
					return True
		return False
	
	def findOrigin(self):
		
		origin = [0,0]
		origin[ROW] = self.blocks[0].currentPosition.row - self.currentDef[0][ROW]
		origin[COL] = self.blocks[0].currentPosition.col - self.currentDef[0][COL]
		return origin
	
	def rotate(self,rotationType):
		
		if self.type != 'O':
			tempBlocks = [[0] * 2 for i in range(4)]		
			origin = self.findOrigin()
			
			if self.type == 'I':
				pieceMatSize = 4
			else:
				pieceMatSize = 3
				
			for i in range(0,4):				
				if rotationType == 'CW':
					tempBlocks[i][ROW] = origin[ROW] + self.currentDef[i][COL]
					tempBlocks[i][COL] = origin[COL] + (pieceMatSize - 1) - self.currentDef[i][ROW]
				else:
					tempBlocks[i][COL] = origin[COL] + self.currentDef[i][ROW]
					tempBlocks[i][ROW] = origin[ROW] + (pieceMatSize - 1) - self.currentDef[i][COL]
									
			if self.rotCollisionCheck(tempBlocks) == False:
				for i in range(0,4):
					self.blocks[i].currentPosition.row = tempBlocks[i][ROW]
					self.blocks[i].currentPosition.col = tempBlocks[i][COL]
					self.currentDef[i][ROW] = self.blocks[i].currentPosition.row - origin[ROW]
					self.currentDef[i][COL] = self.blocks[i].currentPosition.col - origin[COL]

	def spawn(self):

		self.dropScore = 0
		
		origin = [0,3]
		
		for i in range(0,4):		
			self.currentDef[i] = list(pieceDefs[self.type][i])	
		
		spawnTry = 0
		while spawnTry < 2:
			if self.spawnCollisionCheck(origin) == False:
				break
			else: 
				spawnTry = spawnTry + 1
				origin[ROW] = origin[ROW] - 1
				self.gameOverCondition = True
				self.status = 'collided'
					
		for i in range(0,4):
			spawnRow = origin[ROW] + pieceDefs[self.type][i][ROW]			
			spawnCol = origin[COL] + pieceDefs[self.type][i][COL]
			self.blocks[i].currentPosition.row = spawnRow
			self.blocks[i].currentPosition.col = spawnCol
				
	def move(self,lastBlockMath):
	
		if self.status == 'uncreated':
			self.status = 'moving'
			self.blockMath = lastBlockMath			
			self.spawn()
			
		elif self.status == 'moving':			
			
			if key.down.status == 'pressed':			
				if key.xNav.status == 'right':
					if self.movCollisionCheck('down') == True:
						self.createNextMove('noMove')
						self.status = 'collided'
					elif self.movCollisionCheck('downRight') == True:
						self.createNextMove('down')
					else:
						self.createNextMove('downRight')

				elif key.xNav.status == 'left':					
					if self.movCollisionCheck('down') == True:
						self.createNextMove('noMove')
						self.status = 'collided'
					elif self.movCollisionCheck('downLeft') == True:
						self.createNextMove('down')
					else:
						self.createNextMove('downLeft')
						
				else: # 'idle'
					if self.movCollisionCheck('down') == True:
						self.createNextMove('noMove')
						self.status = 'collided'
					else:
						self.createNextMove('down')
					
				self.applyFastMove()
					
			elif key.down.status == 'idle':
				if key.xNav.status == 'right':
					if self.movCollisionCheck('right') == True:
						self.createNextMove('noMove')
					else:
						self.createNextMove('right')
				elif key.xNav.status == 'left':
					if self.movCollisionCheck('left') == True:
						self.createNextMove('noMove')
					else:
						self.createNextMove('left')
				else:
					self.createNextMove('noMove')
					
				self.applyFastMove()
				
				self.slowMoveAction()
					
			else: 
				key.down.status = 'idle'		


# Класс для блоков движущейся фигуры.	
class MovingBlock:

	def __init__(self):

		self.currentPosition = self.currentPositionClass(0,0)
		self.nextPosition = self.NextPositionClass(0,0)
	
	class currentPositionClass:
	
		def __init__(self,row,col):
			self.row = row
			self.col = col
			
	class NextPositionClass:
	
		def __init__(self,row,col):
			self.row = row
			self.col = col	
		

#  game loop		
def gameLoop():		
	
	blockSize = 20 
	boardColNumber = 10 
	boardRowNumber = 20
	boardLineWidth = 10
	blockLineWidth = 1
	scoreBoardWidth = blockSize * (boardColNumber//2)
	boardPosX = DISPLAY_WIDTH*0.3
	boardPosY = DISPLAY_HEIGHT*0.15

	mainBoard = MainBoard(blockSize,boardPosX,boardPosY,boardColNumber,boardRowNumber,boardLineWidth,blockLineWidth,scoreBoardWidth)	
	
	xChange = 0
	
	gameExit = False

	while not gameExit:
		
		for event in pygame.event.get():	
			if event.type == pygame.QUIT: 
				gameExit = True
				
			elif event.type == pygame.KEYDOWN:
				if event.key == pygame.K_LEFT:
					xChange += -1
				elif event.key == pygame.K_RIGHT:
					xChange += 1
				elif event.key == pygame.K_DOWN:
					key.down.status = 'pressed'
				elif event.key == pygame.K_UP:
					if key.rotate.status == 'idle':
						key.rotate.trig = True
						key.rotate.status = 'pressed'
				elif event.key == pygame.K_z:
					if key.cRotate.status == 'idle':
						key.cRotate.trig = True
						key.cRotate.status = 'pressed'
				elif event.key == pygame.K_p:
					if key.pause.status == 'idle':
						key.pause.trig = True
						key.pause.status = 'pressed'
				elif event.key == pygame.K_r:
					if key.restart.status == 'idle':
						key.restart.trig = True
						key.restart.status = 'pressed'
				elif event.key == pygame.K_RETURN:
					key.enter.status = 'pressed'
						
			if event.type == pygame.KEYUP: 
				if event.key == pygame.K_LEFT:
					xChange += 1
				elif event.key == pygame.K_RIGHT:
					xChange += -1
				elif event.key == pygame.K_DOWN:
					key.down.status = 'released'
				elif event.key == pygame.K_UP:
					key.rotate.status = 'idle'
				elif event.key == pygame.K_z:
					key.cRotate.status = 'idle'
				elif event.key == pygame.K_p:
					key.pause.status = 'idle'
				elif event.key == pygame.K_r:
					key.restart.status = 'idle'
				elif event.key == pygame.K_RETURN:
					key.enter.status = 'idle'
			
			if xChange > 0:
				key.xNav.status = 'right'
			elif xChange < 0: 
				key.xNav.status = 'left'	
			else:
				key.xNav.status = 'idle'
		
		gameDisplay.fill(BLACK) 
			
		mainBoard.gameAction()
		mainBoard.draw() 
		gameClock.update() 
		
		pygame.display.update()		
		clock.tick(60) #60 fps

# Main program
key = GameKeyInput()		
gameClock = GameClock()	
gameLoop()	
pygame.quit()
sys.exit()