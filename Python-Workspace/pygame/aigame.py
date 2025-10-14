import pygame

pygame.init()

# Screen settings
screen_width = 800
screen_height = 600
screen = pygame.display.set_mode((screen_width, screen_height))

# Player
player = pygame.Rect(300, 250, 50, 50)
player_speed = 5

clock = pygame.time.Clock()
run = True

while run:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            run = False

    # Fill background
    screen.fill((0, 0, 0))

    # Player movement
    keys = pygame.key.get_pressed()
    if keys[pygame.K_a]:
        player.move_ip(-player_speed, 0)
    if keys[pygame.K_d]:
        player.move_ip(player_speed, 0)
    if keys[pygame.K_w]:
        player.move_ip(0, -player_speed)
    if keys[pygame.K_s]:
        player.move_ip(0, player_speed)

    # Draw player
    pygame.draw.rect(screen, (255, 0, 0), player)

    # Update display
    pygame.display.flip()
    clock.tick(60)

pygame.quit()
