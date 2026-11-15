"""Bot de tickets — Arsenal de Dromund Kaas (ReaperGaming Boutique)."""
import io
import os

import discord

TOKEN = os.environ["DISCORD_TOKEN"]
GUILD_ID = 1085822965268086804
PANEL_CHANNEL_ID = 1571631201096040579   # 🎫┃ouvrir-un-ticket
TICKET_CATEGORY_ID = 1571622895887589427 # ▰▰ [06] TICKETS ▰▰
LOGS_CHANNEL_ID = 1571617393623433358    # 🖥️┃logs
CLIENT_ROLE_ID = 1092353685914386482     # 🎖️ Agent impérial · Client
STAFF_ROLE_IDS = {
    1085827017573941259, 1125122212542824498, 1124335373426905098, 1085826631551156234,
    1085826755476062269, 1381282016691228864, 1085826880265003049, 1085826846660239401,
}
RED = 0xE0303A

# custom_id -> (emoji, libellé, description)
TYPES = {
    "commande": ("🛒", "Commande", "Acheter un addon de l'Arsenal"),
    "support": ("🛰️", "Support", "Un problème avec un achat"),
    "config": ("⚙️", "Config sur mesure", "Demander un devis"),
}

intents = discord.Intents.default()
intents.message_content = True  # pour la transcription des tickets
bot = discord.Client(intents=intents)


def is_staff(member: discord.Member) -> bool:
    return member.guild_permissions.administrator or any(r.id in STAFF_ROLE_IDS for r in member.roles)


def ticket_owner(channel) -> int | None:
    """Le topic d'un ticket vaut 'ticket:<user_id>:<type>'."""
    topic = getattr(channel, "topic", None) or ""
    parts = topic.split(":")
    return int(parts[1]) if len(parts) == 3 and parts[0] == "ticket" and parts[1].isdigit() else None


def panel_view() -> discord.ui.View:
    v = discord.ui.View(timeout=None)
    for key, (emoji, label, _) in TYPES.items():
        v.add_item(discord.ui.Button(label=label, emoji=emoji, style=discord.ButtonStyle.danger, custom_id=f"open:{key}"))
    return v


def ticket_view() -> discord.ui.View:
    v = discord.ui.View(timeout=None)
    v.add_item(discord.ui.Button(label="Livré", emoji="📦", style=discord.ButtonStyle.success, custom_id="deliver"))
    v.add_item(discord.ui.Button(label="Fermer", emoji="🔒", style=discord.ButtonStyle.secondary, custom_id="close"))
    return v


@bot.event
async def on_ready():
    print(f"Connecté : {bot.user}")
    channel = bot.get_channel(PANEL_CHANNEL_ID)
    async for m in channel.history(limit=50):
        if m.author == bot.user and m.components:
            return  # le panneau existe déjà
    embed = discord.Embed(title="📟 RÉQUISITION IMPÉRIALE", color=RED, description=(
        "Choisis le type de demande ci-dessous. Un salon privé s'ouvre avec le staff.\n\n"
        + "\n".join(f"{e} **{l}** — {d}" for e, l, d in TYPES.values())))
    await channel.send(embed=embed, view=panel_view())


@bot.event
async def on_interaction(i: discord.Interaction):
    cid = (i.data or {}).get("custom_id", "")
    if cid.startswith("open:"):
        await open_ticket(i, cid[5:])
    elif cid == "close":
        await close_ticket(i)
    elif cid == "deliver":
        await deliver(i)


async def open_ticket(i: discord.Interaction, kind: str):
    if kind not in TYPES:
        return await i.response.send_message("Type de ticket inconnu.", ephemeral=True)
    category = i.guild.get_channel(TICKET_CATEGORY_ID)
    existing = next((c for c in category.text_channels if ticket_owner(c) == i.user.id), None)
    if existing:
        return await i.response.send_message(f"Tu as déjà un ticket ouvert : {existing.mention}", ephemeral=True)
    emoji, label, _ = TYPES[kind]
    overwrites = dict(category.overwrites)
    overwrites[i.user] = discord.PermissionOverwrite(view_channel=True, send_messages=True, attach_files=True, read_message_history=True)
    overwrites[i.guild.me] = discord.PermissionOverwrite(view_channel=True, send_messages=True, manage_channels=True)
    channel = await category.create_text_channel(
        f"{kind}-{i.user.name}"[:90], topic=f"ticket:{i.user.id}:{kind}", overwrites=overwrites)
    embed = discord.Embed(title=f"{emoji} {label}", color=RED, description=(
        f"Bienvenue {i.user.mention}. Décris ta demande, un membre du staff arrive.\n"
        "Pour une commande, indique l'addon voulu."))
    await channel.send(content=" ".join(f"<@&{r}>" for r in (1085827017573941259, 1124335373426905098)), embed=embed, view=ticket_view())
    await i.response.send_message(f"Ticket ouvert : {channel.mention}", ephemeral=True)


async def deliver(i: discord.Interaction):
    if not is_staff(i.user):
        return await i.response.send_message("Réservé au staff.", ephemeral=True)
    owner = i.guild.get_member(ticket_owner(i.channel) or 0)
    if owner is None:
        return await i.response.send_message("Client introuvable (il a quitté le serveur ?).", ephemeral=True)
    await owner.add_roles(i.guild.get_role(CLIENT_ROLE_ID), reason=f"Livraison par {i.user}")
    await i.response.send_message(f"📦 Commande livrée. {owner.mention} reçoit le rôle Agent impérial et accède à 📦┃livraisons.")


async def close_ticket(i: discord.Interaction):
    if ticket_owner(i.channel) is None:
        return await i.response.send_message("Ce salon n'est pas un ticket.", ephemeral=True)
    if not (is_staff(i.user) or i.user.id == ticket_owner(i.channel)):
        return await i.response.send_message("Tu ne peux pas fermer ce ticket.", ephemeral=True)
    await i.response.send_message("🔒 Fermeture du ticket…")
    lines = [f"[{m.created_at:%d/%m/%Y %H:%M}] {m.author}: {m.content}"
             + "".join(f" [fichier: {a.url}]" for a in m.attachments)
             async for m in i.channel.history(limit=None, oldest_first=True)]
    logs = bot.get_channel(LOGS_CHANNEL_ID)
    await logs.send(f"🗂️ Ticket **#{i.channel.name}** fermé par {i.user.mention}",
                    file=discord.File(io.BytesIO("\n".join(lines).encode()), filename=f"{i.channel.name}.txt"))
    await i.channel.delete(reason=f"Ticket fermé par {i.user}")


if __name__ == "__main__":
    bot.run(TOKEN)
